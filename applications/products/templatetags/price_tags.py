from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def miles(value):
    """Precio sin decimales y con coma de miles (formato peruano): 30000 -> 30,000."""
    try:
        number = Decimal(str(value)).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        return ''
    return f'{number:,}'
