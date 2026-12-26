from datetime import datetime, timedelta
from random import Random

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.categories.models import Category
from apps.priorities.models import Priority
from apps.tickets.models import Ticket, TicketStatus


class PracticeTicketGenerator:
    """Genera tickets ficticios. El mismo código produce siempre los mismos tickets."""

    TOTAL = 60
    FIRST_DAY = datetime(2026, 10, 1)
    DAYS = 61
    # Los tickets creados en los últimos días quedan sin resolver.
    RESOLVABLE_DAYS = 55
    REQUESTERS = (("practica_usuario_1", "Elena", "Ficticia"), ("practica_usuario_2", "Mateo", "Ficticio"))
    TECHNICIANS = (
        ("practica_tecnico_1", "Carla", "Ficticia"),
        ("practica_tecnico_2", "Diego", "Ficticio"),
        ("practica_tecnico_3", "Lucía", "Ficticia"),
    )
    TITLES = {
        "Equipos": "El equipo no enciende",
        "Redes e internet": "Sin conexión a internet",
        "Software": "El programa se cierra solo",
        "Accesos y cuentas": "No puedo entrar al sistema",
        "Impresoras": "La impresora no imprime",
        "Correo electrónico": "No recibo mensajes",
    }
    # Horas habituales de atención de cada prioridad
    USUAL_HOURS = {"Baja": 60, "Media": 22, "Alta": 8, "Crítica": 4}

    def __init__(self, code):
        # Solo se usa random(), cuyo resultado no cambia entre versiones de Python.
        self.random = Random(code)

    @transaction.atomic
    def run(self):
        """Reemplaza los tickets generados antes; no modifica los demás."""
        requesters = [self.account(data, Role.USER) for data in self.REQUESTERS]
        technicians = [self.account(data, Role.TECHNICIAN) for data in self.TECHNICIANS]
        categories = self.catalog(Category, self.TITLES)
        priorities = self.catalog(Priority, self.USUAL_HOURS)
        Ticket.objects.filter(requester__in=requesters).delete()
        for number in range(1, self.TOTAL + 1):
            self.create_ticket(number, requesters, technicians, categories, priorities)
        return self.TOTAL

    def pick(self, items):
        return items[int(self.random.random() * len(items))]

    def account(self, data, role):
        """Devuelve la cuenta ficticia; sin contraseña, nadie puede iniciar sesión con ella."""
        username, first_name, last_name = data
        account = User.objects.filter(username=username).first()
        return account or User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password=None,
            first_name=first_name,
            last_name=last_name,
            role=role,
        )

    def catalog(self, model, names):
        """Busca los registros base del catálogo, en un orden fijo."""
        found = {name: model.objects.filter(name__iexact=name).first() for name in names}
        missing = [name for name, record in found.items() if record is None]
        if missing:
            raise CommandError(f"Faltan datos iniciales: {', '.join(missing)}. Ejecuta seed_initial_data.")
        return list(found.items())

    def create_ticket(self, number, requesters, technicians, categories, priorities):
        requester, technician = self.pick(requesters), self.pick(technicians)
        category_name, category = self.pick(categories)
        priority_name, priority = self.pick(priorities)
        minutes = int(self.random.random() * self.DAYS * 24 * 60)
        created_at = timezone.make_aware(self.FIRST_DAY, timezone.get_default_timezone()) + timedelta(minutes=minutes)
        progress = self.random.random()
        hours = self.USUAL_HOURS[priority_name] * (0.2 + 1.6 * self.random.random())
        if minutes >= self.RESOLVABLE_DAYS * 24 * 60:
            progress *= 0.22
        status = self.status_for(progress)
        resolved_at = closed_at = None
        if status in (TicketStatus.RESOLVED, TicketStatus.CLOSED):
            resolved_at = created_at + timedelta(minutes=int(hours * 60))
        if status == TicketStatus.CLOSED:
            closed_at = resolved_at + timedelta(hours=2)
        ticket = Ticket.objects.create(
            title=f"{self.TITLES[category_name]} ({number})",
            description="Ticket ficticio para la práctica.",
            category=category,
            priority=priority,
            status=status,
            requester=requester,
            assigned_to=None if status == TicketStatus.OPEN else technician,
            resolved_at=resolved_at,
            closed_at=closed_at,
        )
        Ticket.objects.filter(pk=ticket.pk).update(
            created_at=created_at, updated_at=closed_at or resolved_at or created_at
        )

    @staticmethod
    def status_for(progress):
        if progress < 0.12:
            return TicketStatus.OPEN
        if progress < 0.22:
            return TicketStatus.IN_PROGRESS
        return TicketStatus.RESOLVED if progress < 0.6 else TicketStatus.CLOSED


class Command(BaseCommand):
    """Genera los tickets ficticios de una práctica a partir del código del estudiante."""

    help = "Genera los tickets ficticios de una práctica a partir del código que asigna el docente."

    def add_arguments(self, parser):
        parser.add_argument("code", help="Código que asigna el docente.")

    def handle(self, *args, **options):
        code = options["code"].strip().upper()
        if not code:
            raise CommandError("Escribe el código que te asignó el docente.")
        total = PracticeTicketGenerator(code).run()
        self.stdout.write(self.style.SUCCESS(f"Tickets generados con el código {code}: {total}."))
