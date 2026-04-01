"""Email backend that writes messages to a file."""

import logging
from django.core.mail import SafeMIMEText
import json
import fcntl
from screenx.file_utils import join_path
import datetime
import os
from typing import Sequence

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail import EmailMessage
from django.core.mail.backends.base import BaseEmailBackend
from django.core.mail.backends.console import EmailBackend as ConsoleEmailBackend


logger = logging.getLogger(__name__)

class EmailBackend(BaseEmailBackend):
    """
    Writes mails to the target directory (by default ./.mail) in one JSON-ND file per target email address
    """
    def __init__(self, *args, file_path: str | None = None, **kwargs):
        self._console = ConsoleEmailBackend()
        self._fname = None
        if file_path is not None:
            self.file_path = file_path
        else:
            self.file_path = getattr(settings, "EMAIL_FILE_PATH", ".mail")
        self.file_path = os.path.abspath(self.file_path)
        os.makedirs(self.file_path, exist_ok=True)
        if not os.access(self.file_path, os.W_OK):
            # Make sure that self.file_path is writable.
            raise ImproperlyConfigured(f"Could not write to directory: {self.file_path}")
        # Finally, call super().
        # Since we're using the console-based backend as a base,
        # force the stream to be None, so we don't default to stdout
        kwargs["stream"] = None
        super().__init__(*args, **kwargs)

    def write_message(self, message: EmailMessage):
        self._console.write_message(message)
        msg: SafeMIMEText = message.message()
        # logger.info(f"{msg} {type(msg)} {msg.get_payload()}")
        for to in [*message.to, *message.cc, *message.bcc]:
            filename = join_path(self.file_path, to + ".jsonl")
            logger.debug(f"Mail saving to {filename}")
            with open(filename, "at", encoding='utf-8') as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                obj = {
                    "to": message.to,
                    "cc": message.cc,
                    "bcc": message.bcc,
                    "reply_to": message.reply_to,
                    "from": message.from_email,
                    "headers": dict(msg.items()),
                    "extra_headers": message.extra_headers,
                    "subject": message.subject,
                    "message": msg.get_payload(),
                    # "mail": msg.as_string(),
                    "time": datetime.datetime.now(datetime.UTC).isoformat(),
                }

                json.dump(obj, f, indent=None)
                f.write("\n")
            logger.info(f"Mail {message.subject} [{message.from_email} -> {message.to}] saved to {filename}")

    def send_messages(self, email_messages: Sequence[EmailMessage]) -> int:
        """Write all messages to the stream in a thread-safe way."""
        if not email_messages:
            return 0
        msg_count = 0
        for message in email_messages:
            self.write_message(message)
            msg_count += 1
        return msg_count

