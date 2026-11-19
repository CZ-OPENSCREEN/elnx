from django.conf import settings
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("sxnotebook", "0018_recordversion_tsvector"),
    ]

    operations = [
        migrations.RenameField(
            model_name="recordversion",
            old_name="signed_time",
            new_name="approved_time",
        ),
        migrations.RenameField(
            model_name="recordversion",
            old_name="signed_by",
            new_name="approved_by",
        ),
        migrations.AlterField(
            model_name="recordversion",
            name="approved_by",
            field=models.ForeignKey(
                default=None,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="approved_records",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
