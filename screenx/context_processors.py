import json
from collections import defaultdict

from django.contrib.messages import (
    get_messages
)
from django.conf import settings


def common(req):
    messages = defaultdict(list)
    levels = {'success', 'warning', 'error', 'info'}
    for msg in get_messages(req):
        lt = msg.level_tag
        if lt in levels:
            messages[lt].append(msg.message)
    return {
        "html_head": getattr(settings, "HTML_HEAD", []),
        "site_title": getattr(settings, "SITE_TITLE", ""),
        'messages_js': json.dumps(messages),
        "instance_label": settings.INSTANCE_LABEL,
        'START_YEAR': settings.START_YEAR,
        'CURRENT_YEAR': settings.CURRENT_YEAR
    }
