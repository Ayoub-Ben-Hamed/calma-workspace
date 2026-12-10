"""Small presentation helpers shared by every template ({% load calma_ui %})."""
from django import forms, template

register = template.Library()

ROOM_ICONS = {"individual": "bi-person-workspace", "group": "bi-people", "meeting": "bi-easel2", "training": "bi-mortarboard"}
NATURE_ICONS = {
    "individual_revision": "bi-book", "personal_task": "bi-laptop", "group_revision": "bi-people",
    "meeting": "bi-briefcase", "group_training": "bi-mortarboard",
}
ROLE_ICONS = {"manager": "bi-shield-check", "front_desk": "bi-calendar3", "cashier": "bi-cash-coin"}


@register.filter
def bs(bound_field, extra=""):
    """Render a form field with the right Bootstrap class (and is-invalid when it has errors)."""
    widget = bound_field.field.widget
    if isinstance(widget, (forms.CheckboxInput, forms.RadioSelect, forms.CheckboxSelectMultiple)):
        css = "form-check-input"
    elif isinstance(widget, forms.Select):
        css = "form-select"
    else:
        css = "form-control"
    if bound_field.errors:
        css += " is-invalid"
    if extra:
        css += " " + extra
    attrs = {"class": css}
    if bound_field.field.required and not isinstance(widget, forms.CheckboxInput):
        attrs["required"] = True
    return bound_field.as_widget(attrs=attrs)


@register.filter
def is_checkbox(bound_field):
    return isinstance(bound_field.field.widget, forms.CheckboxInput)


@register.filter
def is_multi_checkbox(bound_field):
    return isinstance(bound_field.field.widget, forms.CheckboxSelectMultiple)


@register.filter
def room_icon(room_type):
    return ROOM_ICONS.get(str(room_type), "bi-door-open")


@register.filter
def nature_icon(reservation_type):
    return NATURE_ICONS.get(str(reservation_type), "bi-calendar-check")


@register.filter
def role_icon(role):
    return ROLE_ICONS.get(str(role), "bi-person")


@register.filter
def initials(user):
    first, last = (user.first_name or "").strip(), (user.last_name or "").strip()
    if first or last:
        return ((first[:1]) + (last[:1])).upper()
    return (user.username or "?")[:2].upper()


@register.simple_tag(takes_context=True)
def nav_active(context, *names):
    """'active' when the current URL name (namespace:name, or just namespace:) is one of `names`."""
    match = getattr(context.get("request"), "resolver_match", None)
    if not match:
        return ""
    current = f"{match.namespace}:{match.url_name}" if match.namespace else match.url_name
    for name in names:
        if current == name or (name.endswith(":") and match.namespace == name[:-1]):
            return "active"
    return ""
