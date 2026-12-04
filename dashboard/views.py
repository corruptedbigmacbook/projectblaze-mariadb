from django.shortcuts import render

from django.conf import settings
import os
import pymysql
from django.http import JsonResponse
# Create your views here.

def get_live_metrics():
    sql_path = settings.BASE_DIR / "sql" / "live_metrics.sql"
    query = sql_path.read_text(encoding="utf-8")

    connection = pymysql.connect(
    host=os.getenv("BLAZE_DB_HOST", "127.0.0.1"),
    port=int(os.getenv("BLAZE_DB_PORT", "3307")),
    user=os.getenv("BLAZE_DB_USER", "blaze_sim"),
    password=os.environ["BLAZE_DB_PASSWORD"],
    database=os.getenv("BLAZE_DB_NAME", "blaze_lab"),
    cursorclass=pymysql.cursors.DictCursor,
)

    try:
        with connection.cursor() as cursor:
            cursor.execute(query)
            metrics = cursor.fetchall()
    finally:
        connection.close()

    return metrics


def overview(request):
    metrics = get_live_metrics()

    return render(
        request,
        "dashboard/overview.html",
        {"metrics": metrics}
    )


def live_metrics_api(request):
    metrics = get_live_metrics()

    return JsonResponse({
        "metrics": metrics
    })
