import re
from django import template
from django.utils.safestring import mark_safe
from django.utils.html import escape
from realestateexplainer.models import Container

register = template.Library()

@register.filter
def split_lines(text):
    """
    Split text by newlines and return a list, filtering out empty lines
    """
    if not text:
        return []
    return [line.strip() for line in text.split('\n') if line.strip()]

@register.filter
def linkify_containers(text):
    """
    Convert /*container_name*/ syntax to clickable links
    """
    if not text:
        return text
    
    def replace_container_ref(match):
        container_name = match.group(1).strip()
        try:
            # Try to find the container by title (exact match)
            container = Container.objects.get(title=container_name)
            slug = container.slug
            return f'<a href="/definitions/{slug}/" class="container-link">{escape(container_name)}</a>'
        except Container.DoesNotExist:
            # If no exact match, try case-insensitive match
            try:
                container = Container.objects.get(title__iexact=container_name)
                slug = container.slug
                return f'<a href="/definitions/{slug}/" class="container-link">{escape(container_name)}</a>'
            except Container.DoesNotExist:
                # If container not found, just return the text without a link
                return escape(container_name)
    
    # Find all /*...*/ patterns and replace with links
    result = re.sub(r'/\*([^*]+)\*/', replace_container_ref, text)
    return mark_safe(result)


@register.filter
def format_definition(text):
    """
    Format definition text with:
    - `/b text /b` for bold
    - `[text]` for italic (examples)
    - `-` at line start for bullet points
    """
    if not text:
        return text
    
    # Escape HTML first so user-entered markup is shown as text
    text = escape(text)
    
    # First, handle bold: /b text /b -> <strong>text</strong>
    # Tags must be separated from the text by whitespace so "/" inside the text is allowed
    text = re.sub(r'/b\s+(.+?)\s+/b', r'<strong>\1</strong>', text, flags=re.DOTALL)
    
    # Handle italic/examples: [text] -> <em>text</em>
    text = re.sub(r'\[([^\]]+)\]', r'<em>\1</em>', text)
    
    # Handle bullet points: lines starting with - become <li> items
    lines = text.split('\n')
    result_lines = []
    in_list = False
    
    for line in lines:
        stripped = line.strip()
        if stripped.startswith('-'):
            if not in_list:
                result_lines.append('<ul>')
                in_list = True
            # Remove the dash and strip whitespace
            list_item = stripped[1:].strip()
            result_lines.append(f'<li>{list_item}</li>')
        else:
            if in_list:
                result_lines.append('</ul>')
                in_list = False
            if stripped:  # Only add non-empty lines
                result_lines.append(f'<p>{stripped}</p>')
    
    # Close list if still open
    if in_list:
        result_lines.append('</ul>')
    
    result = '\n'.join(result_lines)
    
    # Apply linkify_containers to the result
    result = linkify_containers(result)
    
    return mark_safe(result)
