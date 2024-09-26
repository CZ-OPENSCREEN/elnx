from django.contrib.auth.models import get_user_model

from .celery import app
from .imports import get_import_cls


User = get_user_model()


@app.task()
def upload_file(user_id, type, path, name, content_type, params):
	user = User.objects.get(pk=user_id)
	import_obj = get_import_cls(type)()
	with open(path, "rb") as of:
		of.content_type = content_type
		status, msg = import_obj.file_check(of)
