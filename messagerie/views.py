from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.models import Section
from core.vues import Liste
from producteurs.models import Producteur

from .models import ConfigurationWhatsApp, MessageWhatsApp
from .services import envoyer, envoyer_en_attente, file_annonce


class MessageListe(Liste):
    model = MessageWhatsApp
    filtres = ("statut", "type_message")
    champs_recherche = ("numero", "producteur__nom", "producteur__prenoms", "producteur__code")

    def get_queryset(self):
        return super().get_queryset().select_related("producteur")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(config=ConfigurationWhatsApp.courante(), statuts=MessageWhatsApp.STATUT_CHOICES,
                   types=MessageWhatsApp.TYPE_CHOICES,
                   en_attente=MessageWhatsApp.objects.filter(statut="en_attente").count(),
                   abonnes=Producteur.objects.filter(actif=True, accepte_whatsapp=True).count())
        return ctx


@require_POST
@login_required
@permission_required("messagerie.add_messagewhatsapp", raise_exception=True)
def envoyer_maintenant(request):
    config = ConfigurationWhatsApp.courante()
    if not config.prete:
        messages.error(request, "WhatsApp n'est pas configuré : Paramètres → Configuration WhatsApp.")
    else:
        n = envoyer_en_attente()
        reste = MessageWhatsApp.objects.filter(statut="en_attente").count()
        messages.success(request, f"{n} message(s) envoyé(s)." + (f" {reste} en attente (connexion ?)." if reste else ""))
    return redirect("messagerie:liste")


@require_POST
@login_required
@permission_required("messagerie.add_messagewhatsapp", raise_exception=True)
def renvoyer(request, pk):
    message = get_object_or_404(MessageWhatsApp, pk=pk)
    message.statut, message.erreur = "en_attente", ""
    message.save(update_fields=["statut", "erreur"])
    envoyer(message)
    messages.info(request, f"Message {message.get_statut_display().lower()}.")
    return redirect("messagerie:liste")


class AnnonceForm(forms.Form):
    texte = forms.CharField(
        label="Message", max_length=900, widget=forms.Textarea(attrs={"rows": 4}),
        help_text="Ex. : « Le prix du jour est de 2 900 F/kg. Pesées au magasin central demain dès 7 h. »",
    )
    section = forms.ModelChoiceField(label="Section", queryset=Section.objects.all(), required=False,
                                     empty_label="Tous les producteurs")


@login_required
@permission_required("messagerie.add_messagewhatsapp", raise_exception=True)
def annonce(request):
    form = AnnonceForm(request.POST or None)
    producteurs = Producteur.objects.filter(actif=True, accepte_whatsapp=True)
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["section"]:
            producteurs = producteurs.filter(section=form.cleaned_data["section"])
        if not ConfigurationWhatsApp.courante().actif:
            messages.error(request, "WhatsApp n'est pas activé : Paramètres → Configuration WhatsApp.")
        else:
            prepares = file_annonce(form.cleaned_data["texte"].replace("\n", " "), producteurs)
            messages.success(request, f"Annonce préparée pour {len(prepares)} producteur(s) ; envoi en cours.")
            envoyer_en_attente()
            return redirect("messagerie:liste")
    return render(request, "form.html", {
        "form": form, "titre": f"Annonce WhatsApp aux producteurs ({producteurs.count()} ont accepté)",
    })
