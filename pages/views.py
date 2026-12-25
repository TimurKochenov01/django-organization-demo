from django.contrib import messages
from django.shortcuts import render, redirect
from django.urls import reverse

from appeals.forms import AppealForm
from appeals.services.submission import save_appeal


def index(request):
    if request.method == "POST":
        form = AppealForm(request.POST, request.FILES)
        if form.is_valid():
            save_appeal(form)
            messages.success(request, "Тестовое обращение сохранено локально.")
            return redirect(reverse("pages:index") + "#appeal")
        messages.error(request, "Проверьте заполнение формы.")
    else:
        form = AppealForm()
    return render(request, "pages/index.html", {"form": form})


def privacy_policy(request):
    return render(request, "pages/privacy.html")


def consent_full(request):
    return render(request, "pages/consent_full.html")
