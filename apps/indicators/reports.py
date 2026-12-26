from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F, Q, Value

from apps.tickets.models import Ticket, TicketStatus


class IndicatorReport:
    """Calcula los indicadores de los tickets creados entre dos fechas, ambas incluidas."""

    RESOLVED = Q(status__in=(TicketStatus.RESOLVED, TicketStatus.CLOSED), resolved_at__isnull=False)
    RESOLUTION_TIME = ExpressionWrapper(F("resolved_at") - F("created_at"), output_field=DurationField())
    SLA_LIMIT = ExpressionWrapper(
        F("priority__sla_policy__hours") * Value(timedelta(hours=1)), output_field=DurationField()
    )

    def __init__(self, date_from=None, date_to=None):
        self.date_from = date_from
        self.date_to = date_to

    def build(self):
        """Devuelve los indicadores generales, por categoría y por técnico."""
        tickets = self.tickets()
        return {
            "date_from": self.date_from,
            "date_to": self.date_to,
            **self.summarize(tickets.aggregate(**self.metrics())),
            "by_category": self.by_category(tickets),
            "by_technician": self.by_technician(tickets),
        }

    def tickets(self):
        """Filtra por la fecha de creación en la zona horaria del sistema."""
        tickets = Ticket.objects.order_by()
        if self.date_from:
            tickets = tickets.filter(created_at__date__gte=self.date_from)
        if self.date_to:
            tickets = tickets.filter(created_at__date__lte=self.date_to)
        return tickets.annotate(resolution_time=self.RESOLUTION_TIME, sla_limit=self.SLA_LIMIT)

    def metrics(self):
        """Define los cálculos que se aplican a cada grupo de tickets."""
        return {
            "total": Count("pk"),
            "resolved": Count("pk", filter=self.RESOLVED),
            "average": Avg("resolution_time", filter=self.RESOLVED),
            "evaluated": Count("pk", filter=self.RESOLVED & Q(sla_limit__isnull=False)),
            "met": Count("pk", filter=self.RESOLVED & Q(resolution_time__lte=F("sla_limit"))),
        }

    def by_category(self, tickets):
        """Agrupa los indicadores por categoría."""
        rows = tickets.values("category_id", "category__name").annotate(**self.metrics())
        return self.sort_groups(self.group(row["category_id"], row["category__name"], row) for row in rows)

    def by_technician(self, tickets):
        """Agrupa los indicadores por técnico asignado."""
        person = ("assigned_to_id", "assigned_to__first_name", "assigned_to__last_name", "assigned_to__username")
        rows = tickets.filter(assigned_to__isnull=False).values(*person).annotate(**self.metrics())
        return self.sort_groups(self.group(row["assigned_to_id"], self.person_name(row), row) for row in rows)

    def group(self, pk, name, row):
        return {"id": pk, "name": name, **self.summarize(row)}

    @staticmethod
    def sort_groups(groups):
        return sorted(groups, key=lambda group: (group["name"].lower(), group["id"]))

    @staticmethod
    def person_name(row):
        full_name = f"{row['assigned_to__first_name']} {row['assigned_to__last_name']}".strip()
        return full_name or row["assigned_to__username"]

    @classmethod
    def summarize(cls, row):
        """Convierte los cálculos de la base de datos en los valores de la respuesta."""
        average, evaluated = row["average"], row["evaluated"]
        return {
            "total": row["total"],
            "resolved": row["resolved"],
            "average_resolution_hours": cls.one_decimal(average.total_seconds(), 3600) if average is not None else None,
            "sla_evaluated": evaluated,
            "sla_met": row["met"],
            "sla_compliance_percentage": cls.one_decimal(row["met"] * 100, evaluated) if evaluated else None,
        }

    @staticmethod
    def one_decimal(value, divisor):
        return float((Decimal(str(value)) / divisor).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
