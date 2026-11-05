import logging
from typing import Iterable, Any, Callable, cast, Sequence, Iterator
from django.db.backends.utils import CursorWrapper

from django.db import models, transaction, connections
from django.db.models.expressions import RawSQL

logger = logging.getLogger(__name__)

def dictfetchall(cursor: CursorWrapper):
    "Return all rows from a cursor as a dict"

    if cursor.description is not None:
        columns = [col[0] for col in cursor.description]

        return [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    else:
        return []


def get_cursor(db="default") -> CursorWrapper:
    cursor = connections[db].cursor()
    return cursor


def sql(sql_val, params=None, db="default") -> list[dict[str, Any]]:
    cursor = get_cursor(db)
    cursor.execute(sql_val, params)
    return dictfetchall(cursor)


class ArrayToString(models.Func):
    template = "%(function)s(%(expressions)s, '%(delimiter)s')"

    def __init__(self, expression, delimiter, *, function='array_to_string'):
        self.function = function
        super().__init__(expression, delimiter=delimiter, output_field=models.TextField())


def get_next_id(model_class: type[models.Model]):
    """ Manually assigns model ID from the PostgreSQL serial sequence """
    table = model_class._meta.db_table
    id_column = model_class._meta.pk.name
    with get_cursor() as cur:
        cur.execute("SELECT nextval(pg_get_serial_sequence(%s, %s))", [table, id_column])
        return cur.fetchone()[0]


def order_by_pks(ids, field="pk"):
    """
        Preserve order of objects in queryset given by PKs

        Usage: Model.objects.filter(pk__in=pks).order_by(order_by_pks(pks))
    """
    return models.Case(
        *[models.When(then=pos, **{field: i}) for pos, i in enumerate(ids)]
    )


def tag_update(queryset: models.QuerySet[models.Model], tag: str, *, add: bool = True):
    from django.contrib.contenttypes import models as ct_models
    from taggit import models as tg_models

    pks = {q.pk for q in queryset}
    Model = queryset.model
    ct = ct_models.ContentType.objects.get_for_model(Model)
    if not add:
        tg_models.TaggedItem.objects.filter(
            tag__name__iexact=tag, content_type=ct, object_id__in=pks
        ).delete()
        return

    tag_model, _ = tg_models.Tag.objects.get_or_create(name__iexact=tag, defaults={"name": tag})
    tagged = set(tg_models.TaggedItem.objects.filter(
        tag=tag_model, object_id__in=pks, content_type=ct
    ).values_list("object_id", flat=True))
    bulk = []
    for pk in pks - tagged:
        bulk.append(tg_models.TaggedItem(tag=tag_model, content_type=ct, object_id=pk))
    if bulk:
        tg_models.TaggedItem.objects.bulk_create(bulk, batch_size=1000)




def replace_all_records(
    model: type[models.Model], records: Iterable[models.Model], *, batch_size: int | None = None
) -> None:
    with transaction.atomic():
        model.objects.all().delete()
        model.objects.bulk_create(records, batch_size=batch_size)


class RawCheckCondition(RawSQL):
    """Allows using RawSQL in conditionals such as check constraint."""

    conditional = True

    def __init__(self, expr: str, params: Sequence = ()):
        super().__init__(expr, params, output_field=models.BooleanField())
