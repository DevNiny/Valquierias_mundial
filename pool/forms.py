from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Prediction, Profile


class ParticipantRegistrationForm(UserCreationForm):
    first_name = forms.CharField(label="Nombre", max_length=80)
    last_name = forms.CharField(label="Apellido", max_length=80)
    email = forms.EmailField(label="Correo")
    phone_number = forms.CharField(
        label="Celular +57",
        max_length=20,
        widget=forms.TextInput(attrs={"placeholder": "+57 300 123 4567"}),
    )
    participant_type = forms.ChoiceField(
        label="Tipo de participante",
        choices=Profile.PARTICIPANT_TYPE_CHOICES,
    )
    payment_receipt = forms.FileField(
        label="Comprobante de pago",
        help_text="Paga $80.000 por Nequi al 3228444128 y sube el comprobante en JPG, PNG o PDF.",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            "first_name",
            "last_name",
            "email",
            "phone_number",
            "participant_type",
            "payment_receipt",
            "password1",
            "password2",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
        self.fields["password1"].help_text = ""
        self.fields["password2"].help_text = ""

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe una cuenta con este correo.")
        return email

    def clean_phone_number(self):
        value = self.cleaned_data["phone_number"].strip().replace(" ", "").replace("-", "")
        if value.startswith("+57"):
            local_number = value[3:]
        elif value.startswith("57") and len(value) > 10:
            local_number = value[2:]
        else:
            local_number = value

        if not local_number.isdigit() or len(local_number) != 10:
            raise forms.ValidationError("Ingresa un celular colombiano valido de 10 digitos.")
        return f"+57{local_number}"

    def clean_payment_receipt(self):
        receipt = self.cleaned_data["payment_receipt"]
        allowed_content_types = {"image/jpeg", "image/png", "application/pdf"}
        if not receipt.name.lower().endswith((".jpg", ".jpeg", ".png", ".pdf")):
            raise forms.ValidationError("El archivo debe terminar en .jpg, .jpeg, .png o .pdf.")
        if receipt.content_type not in allowed_content_types:
            raise forms.ValidationError("Sube un comprobante en JPG, PNG o PDF.")
        if receipt.size > 5 * 1024 * 1024:
            raise forms.ValidationError("El comprobante no puede pesar mas de 5 MB.")
        return receipt

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["email"]
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        if commit:
            user.save()

        user.profile.display_name = f"{user.first_name} {user.last_name}".strip()
        user.profile.phone_number = self.cleaned_data["phone_number"]
        user.profile.participant_type = self.cleaned_data["participant_type"]
        user.profile.payment_receipt = self.cleaned_data["payment_receipt"]
        if commit:
            user.profile.save()
        return user


class EmailAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(
        label="Correo",
        widget=forms.EmailInput(attrs={"autofocus": True, "class": "form-control"}),
    )
    password = forms.CharField(
        label="Contrasena",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password", "class": "form-control"}),
    )


class PredictionForm(forms.ModelForm):
    class Meta:
        model = Prediction
        fields = ("predicted_home_score", "predicted_away_score")
        labels = {
            "predicted_home_score": "Local",
            "predicted_away_score": "Visitante",
        }
        widgets = {
            "predicted_home_score": forms.NumberInput(attrs={"min": 0, "class": "form-control"}),
            "predicted_away_score": forms.NumberInput(attrs={"min": 0, "class": "form-control"}),
        }
