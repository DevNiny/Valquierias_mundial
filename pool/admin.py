from django.contrib import admin, messages
from django.utils.html import format_html

from .models import Match, Prediction, Profile, ScoreRule, Team


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = (
        "display_name",
        "user",
        "phone_number",
        "receipt_link",
        "account_active",
        "created_at",
    )
    list_filter = ("user__is_active",)
    exclude = ("participant_type",)
    readonly_fields = ("receipt_link",)
    search_fields = ("display_name", "user__username", "user__email", "phone_number")
    actions = ("delete_accounts_for_invalid_payment",)

    @admin.display(boolean=True, description="Cuenta activa")
    def account_active(self, obj):
        return obj.user.is_active

    @admin.display(description="Comprobante")
    def receipt_link(self, obj):
        if not obj.payment_receipt:
            return "Sin comprobante"
        return format_html('<a href="{}" target="_blank" rel="noopener">Ver archivo</a>', obj.payment_receipt.url)

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        if not request.user.is_superuser:
            actions.pop("delete_accounts_for_invalid_payment", None)
        return actions

    def has_delete_permission(self, request, obj=None):
        # Use the account deletion action so a profile is not removed alone.
        return False

    @admin.action(description="Eliminar cuentas seleccionadas por pago no validado")
    def delete_accounts_for_invalid_payment(self, request, queryset):
        if not request.user.is_superuser:
            self.message_user(request, "Solo el superadmin puede eliminar cuentas.", level=messages.ERROR)
            return
        deleted = 0
        for profile in queryset.select_related("user"):
            if profile.user.is_superuser:
                continue
            profile.payment_receipt.delete(save=False)
            profile.user.delete()
            deleted += 1
        self.message_user(request, f"{deleted} cuenta(s) eliminada(s).")


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ("name", "short_name", "flag_emoji")
    search_fields = ("name", "short_name")


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = (
        "home_team_name",
        "away_team_name",
        "starts_at",
        "status",
        "stage",
        "home_score",
        "away_score",
    )
    list_select_related = ("home_team", "away_team")
    list_editable = ("status", "home_score", "away_score")
    list_filter = ("status", "stage", "starts_at")
    search_fields = ("home_team__name", "away_team__name", "venue")

    @admin.display(ordering="home_team__name", description="Equipo local")
    def home_team_name(self, obj):
        return obj.home_team.name

    @admin.display(ordering="away_team__name", description="Equipo visitante")
    def away_team_name(self, obj):
        return obj.away_team.name

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        field = super().formfield_for_foreignkey(db_field, request, **kwargs)
        if db_field.name in {"home_team", "away_team"}:
            field.label_from_instance = lambda team: team.name
        return field

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.has_result:
            rule = ScoreRule.current()
            for prediction in obj.predictions.all():
                prediction.calculate_points(rule=rule)


@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):
    list_display = (
        "participant",
        "match",
        "predicted_home_score",
        "predicted_away_score",
        "points",
        "updated_at",
    )
    list_filter = ("match__stage",)
    search_fields = ("participant__username", "match__home_team__name", "match__away_team__name")


@admin.register(ScoreRule)
class ScoreRuleAdmin(admin.ModelAdmin):
    list_display = (
        "active",
        "participation_points",
        "outcome_points",
        "exact_score_points",
    )
    readonly_fields = (
        "active",
        "participation_points",
        "outcome_points",
        "exact_score_points",
    )

    def has_add_permission(self, request):
        return not ScoreRule.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
