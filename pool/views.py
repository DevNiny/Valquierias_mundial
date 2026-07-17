from decimal import Decimal, ROUND_HALF_UP

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.db.models import Count, Exists, OuterRef, Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import ParticipantRegistrationForm, PredictionForm
from .models import Match, Prediction, ScoreRule


PRIZES = (
    {
        "position": 1,
        "place": "Primer puesto",
        "amount": 1000000,
        "award": "$1.000.000",
        "description": "Premio en efectivo.",
        "note": "",
    },
    {
        "position": 2,
        "place": "Segundo puesto",
        "amount": 200000,
        "award": "$200.000",
        "description": "Premio en efectivo.",
        "note": "",
    },
    {
        "position": 3,
        "place": "Tercer puesto",
        "amount": 100000,
        "award": "$100.000",
        "description": "Premio en efectivo.",
        "note": "",
    },
    {
        "position": 4,
        "place": "Cuarto puesto",
        "amount": 50000,
        "award": "$50.000",
        "description": "Premio en efectivo.",
        "note": "",
    },
    {
        "position": 5,
        "place": "Quinto puesto",
        "amount": 25000,
        "award": "$25.000",
        "description": "Premio en efectivo.",
        "note": "",
    },
)


def short_player_name(user):
    full_name = user.profile.display_name or user.get_full_name() or user.email or user.username
    return full_name.split()[0] if full_name else user.username


def landing(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "pool/landing.html")


def register(request):
    if request.method == "POST":
        form = ParticipantRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            login(request, user, backend="pool.backends.EmailBackend")
            messages.success(request, "Bienvenida a la Polla Mundialista 2026.")
            return redirect("dashboard")
    else:
        form = ParticipantRegistrationForm()
    return render(request, "pool/register.html", {"form": form})


def prediction_status(prediction):
    if not prediction.match.has_score:
        return "Participando", "participation"
    if (
        prediction.predicted_home_score == prediction.match.home_score
        and prediction.predicted_away_score == prediction.match.away_score
    ):
        return "Marcador exacto", "exact"

    predicted_diff = prediction.predicted_home_score - prediction.predicted_away_score
    real_diff = prediction.match.home_score - prediction.match.away_score
    same_outcome = (
        (predicted_diff > 0 and real_diff > 0)
        or (predicted_diff < 0 and real_diff < 0)
        or (predicted_diff == 0 and real_diff == 0)
    )

    if same_outcome:
        return "Ganador o empate", "outcome"
    return "Participando", "participation"


def build_live_match_columns():
    return list(
        Match.objects.filter(status=Match.STATUS_LIVE)
        .select_related("home_team", "away_team")
        .order_by("starts_at", "id")
    )


def build_ranking_rows(live_matches=None, rule=None):
    live_matches = live_matches if live_matches is not None else build_live_match_columns()
    rule = rule or ScoreRule.current()
    live_match_ids = {match.id for match in live_matches}
    users = (
        User.objects.filter(is_active=True, is_staff=False)
        .select_related("profile")
        .prefetch_related(
            Prefetch(
                "predictions",
                queryset=Prediction.objects.filter(
                    match__status__in=[Match.STATUS_LIVE, Match.STATUS_FINISHED]
                ).select_related("match"),
            )
        )
        .annotate(prediction_count=Count("predictions"))
    )
    rows = []

    for user in users:
        final_points = 0
        live_points = 0
        predictions_by_match = {}
        for prediction in user.predictions.all():
            match = prediction.match
            predictions_by_match[match.id] = prediction
            if match.is_finished:
                final_points += prediction.points_for_score(match.home_score, match.away_score, rule=rule)
            elif match.id in live_match_ids:
                live_points += prediction.points_for_score(match.home_score, match.away_score, rule=rule)

        live_cells = []
        for match in live_matches:
            prediction = predictions_by_match.get(match.id)
            if prediction:
                points = prediction.points_for_score(match.home_score, match.away_score, rule=rule)
                label, tone = prediction_status(prediction)
                predicted_score = f"{prediction.predicted_home_score} - {prediction.predicted_away_score}"
            else:
                points = 0
                label = "Sin pronostico"
                tone = "muted"
                predicted_score = "-"

            live_cells.append(
                {
                    "match_id": match.id,
                    "predicted_score": predicted_score,
                    "points": points,
                    "status": label,
                    "tone": tone,
                }
            )

        rows.append(
            {
                "id": user.id,
                "name": user.profile.display_name or user.get_full_name() or user.email or user.username,
                "short_name": short_player_name(user),
                "prediction_count": user.prediction_count,
                "final_points": final_points,
                "live_points": live_points,
                "total_points": final_points + live_points,
                "live_cells": live_cells,
            }
        )

    rows.sort(key=lambda row: (-row["total_points"], -row["live_points"], row["name"]))
    for index, row in enumerate(rows, start=1):
        row["position"] = index
    return rows


def build_live_matches(live_matches=None):
    live_matches = live_matches if live_matches is not None else build_live_match_columns()
    return [
        {
            "id": match.id,
            "name": f"{match.home_team} vs {match.away_team}",
            "short_name": f"{match.home_team.short_name or match.home_team.name} vs {match.away_team.short_name or match.away_team.name}",
            "stage": match.get_stage_display(),
            "score": f"{match.home_score} - {match.away_score}" if match.has_score else "0 - 0",
        }
        for match in live_matches
    ]


def get_ranking():
    return build_ranking_rows()


def format_prize_currency(amount):
    amount = Decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if amount == amount.to_integral_value():
        return f"${int(amount):,}".replace(",", ".")

    whole, cents = f"{amount:,.2f}".split(".")
    return f"${whole.replace(',', '.')},{cents}"


def build_prize_groups(ranking_rows):
    groups = []
    for row in ranking_rows:
        if groups and groups[-1]["total_points"] == row["total_points"]:
            groups[-1]["leaders"].append(row)
            continue

        if len(groups) == len(PRIZES):
            break

        groups.append(
            {
                "position": len(groups) + 1,
                "total_points": row["total_points"],
                "leaders": [row],
            }
        )
    return {group["position"]: group for group in groups}


def prizes(request):
    groups_by_position = {}
    if request.user.is_authenticated:
        groups_by_position = build_prize_groups(build_ranking_rows())

    prize_rows = []
    for prize in PRIZES:
        prize_row = dict(prize)
        prize_group = groups_by_position.get(prize["position"], {})
        leaders = prize_group.get("leaders", [])
        tie_count = len(leaders)
        prize_row["leaders"] = leaders
        prize_row["tie_count"] = tie_count
        prize_row["split_award"] = format_prize_currency(
            Decimal(prize["amount"]) / tie_count if tie_count else prize["amount"]
        )
        prize_rows.append(prize_row)

    return render(
        request,
        "pool/prizes.html",
        {
            "prizes": prize_rows,
            "show_provisional_positions": request.user.is_authenticated,
        },
    )


@login_required
def dashboard(request):
    live_match_models = build_live_match_columns()
    rule = ScoreRule.current()
    ranking = build_ranking_rows(live_match_models, rule=rule)
    match_query = Match.objects.select_related("home_team", "away_team")
    upcoming_matches = match_query.filter(starts_at__gte=timezone.now())[:4]
    recent_matches = match_query.filter(starts_at__lt=timezone.now()).order_by("-starts_at")[:4]
    return render(
        request,
        "pool/dashboard.html",
        {
            "ranking": ranking,
            "live_matches": build_live_matches(live_match_models),
            "has_live_matches": bool(live_match_models),
            "upcoming_matches": upcoming_matches,
            "recent_matches": recent_matches,
        },
    )


@login_required
def ranking(request):
    live_match_models = build_live_match_columns()
    rule = ScoreRule.current()
    return render(
        request,
        "pool/ranking.html",
        {
            "ranking": build_ranking_rows(live_match_models, rule=rule),
            "live_matches": build_live_matches(live_match_models),
            "has_live_matches": bool(live_match_models),
        },
    )


@login_required
def ranking_live_data(request):
    cached_payload = cache.get(settings.LIVE_RANKING_CACHE_KEY)
    if cached_payload is not None:
        return JsonResponse(cached_payload)

    live_match_models = build_live_match_columns()
    rule = ScoreRule.current()
    payload = {
        "ranking": build_ranking_rows(live_match_models, rule=rule),
        "live_matches": [
            {
                "id": match.id,
                "name": f"{match.home_team} vs {match.away_team}",
                "short_name": f"{match.home_team.short_name or match.home_team.name} vs {match.away_team.short_name or match.away_team.name}",
                "stage": match.get_stage_display(),
                "score": f"{match.home_score} - {match.away_score}" if match.has_score else "0 - 0",
            }
            for match in live_match_models
        ],
        "updated_at": timezone.localtime().strftime("%H:%M:%S"),
    }
    cache.set(settings.LIVE_RANKING_CACHE_KEY, payload, settings.LIVE_RANKING_CACHE_SECONDS)
    return JsonResponse(payload)


def participant_match_rows(matches, predictions_by_match, show_points=False, rule=None):
    rows = []
    for match in matches:
        prediction = predictions_by_match.get(match.id)
        points = None
        if show_points and prediction and match.has_result:
            points = prediction.points_for_score(match.home_score, match.away_score, rule=rule)
        rows.append(
            {
                "match": match,
                "prediction": prediction,
                "points": points,
                "points_available": points is not None,
                "show_points": show_points,
            }
        )
    return rows


@login_required
def participant_predictions(request, user_id):
    participant = get_object_or_404(
        User.objects.select_related("profile"),
        pk=user_id,
        is_active=True,
        is_staff=False,
    )
    match_query = Match.objects.select_related("home_team", "away_team")
    predictions_by_match = {
        prediction.match_id: prediction
        for prediction in Prediction.objects.filter(participant=participant)
    }
    upcoming_matches = list(
        match_query.filter(
            status=Match.STATUS_SCHEDULED,
            starts_at__gte=timezone.now(),
        ).order_by("starts_at", "id")[:4]
    )
    live_matches = list(
        match_query.filter(status=Match.STATUS_LIVE).order_by("starts_at", "id")
    )
    finished_matches = list(
        match_query.filter(status=Match.STATUS_FINISHED).order_by("-starts_at", "id")
    )
    rule = ScoreRule.current() if finished_matches else None

    return render(
        request,
        "pool/participant_predictions.html",
        {
            "participant": participant,
            "participant_sections": [
                {
                    "title": "Proximos 4 partidos",
                    "tone": "upcoming",
                    "empty_message": "No hay partidos proximos programados.",
                    "rows": participant_match_rows(upcoming_matches, predictions_by_match),
                },
                {
                    "title": "Partidos en juego",
                    "tone": "live",
                    "empty_message": "No hay partidos en juego.",
                    "rows": participant_match_rows(live_matches, predictions_by_match),
                },
                {
                    "title": "Partidos finalizados",
                    "tone": "finished",
                    "empty_message": "Aun no hay partidos finalizados.",
                    "rows": participant_match_rows(
                        finished_matches,
                        predictions_by_match,
                        show_points=True,
                        rule=rule,
                    ),
                },
            ],
        },
    )


@login_required
def match_list(request):
    prediction_filter = request.GET.get("pronostico", "all")
    prediction_exists = Prediction.objects.filter(
        participant=request.user,
        match=OuterRef("pk"),
    )
    matches = Match.objects.select_related("home_team", "away_team").annotate(
        has_user_prediction=Exists(prediction_exists),
    )

    if prediction_filter == "pending":
        matches = matches.filter(has_user_prediction=False)
    elif prediction_filter == "predicted":
        matches = matches.filter(has_user_prediction=True)
    else:
        prediction_filter = "all"

    match_sections = [
        {
            "title": "En juego",
            "tone": "live",
            "matches": list(
                matches.filter(status=Match.STATUS_LIVE).order_by("starts_at", "id")
            ),
        },
        {
            "title": "Programados",
            "tone": "scheduled",
            "matches": list(
                matches.filter(status=Match.STATUS_SCHEDULED).order_by("starts_at", "id")
            ),
        },
        {
            "title": "Finalizados",
            "tone": "finished",
            "matches": list(
                matches.filter(status=Match.STATUS_FINISHED).order_by("-starts_at", "id")
            ),
        },
    ]
    user_predictions = {
        prediction.match_id: prediction
        for prediction in Prediction.objects.filter(participant=request.user)
    }
    return render(
        request,
        "pool/match_list.html",
        {
            "match_sections": match_sections,
            "filtered_match_count": sum(len(section["matches"]) for section in match_sections),
            "prediction_filter": prediction_filter,
            "prediction_counts": {
                "all": Match.objects.count(),
                "pending": Match.objects.exclude(id__in=user_predictions).count(),
                "predicted": len(user_predictions),
            },
            "user_predictions": user_predictions,
        },
    )


@login_required
def predict_match(request, match_id):
    match = get_object_or_404(Match.objects.select_related("home_team", "away_team"), pk=match_id)
    prediction = Prediction.objects.filter(participant=request.user, match=match).first()

    if match.has_started:
        messages.warning(request, "Este partido ya inicio. El pronostico esta bloqueado.")
        return redirect("matches")

    if request.method == "POST":
        form = PredictionForm(request.POST, instance=prediction)
        if form.is_valid():
            prediction = form.save(commit=False)
            prediction.participant = request.user
            prediction.match = match
            prediction.save()
            messages.success(request, "Pronostico guardado.")
            return redirect("matches")
    else:
        form = PredictionForm(instance=prediction)

    return render(request, "pool/predict_match.html", {"form": form, "match": match})


def rules(request):
    return render(request, "pool/rules.html", {"rule": ScoreRule.current()})
