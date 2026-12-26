from rest_framework import serializers


class IndicatorFilterSerializer(serializers.Serializer):
    """Rango de fechas de creación con el que se calculan los indicadores."""

    INVALID_DATE = {"invalid": "Escribe la fecha con el formato AAAA-MM-DD."}

    date_from = serializers.DateField(required=False, error_messages=INVALID_DATE)
    date_to = serializers.DateField(required=False, error_messages=INVALID_DATE)

    def validate(self, attrs):
        date_from, date_to = attrs.get("date_from"), attrs.get("date_to")
        if date_from and date_to and date_from > date_to:
            raise serializers.ValidationError(
                {"date_from": "La fecha inicial debe ser menor o igual que la fecha final."}
            )
        return attrs
