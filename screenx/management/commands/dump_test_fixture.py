from typing import cast
from django.db.models import QuerySet
from collections import defaultdict
from django.db.models import ForeignKey
import gzip
import os
from typing import Literal

from django.apps import apps
from django.core import serializers
from django.core.management.base import BaseCommand
from django.db import DEFAULT_DB_ALIAS, connections
from django.db.models import Model, Q

import screenx.models
import sxcm.models

config: dict[str | type[Model], Literal['all'] | Q] = {
    screenx.models.User: 'all',
    screenx.models.UserGroup: 'all',
    screenx.models.UserToGroup: 'all',
    screenx.models.Project: 'all',
    screenx.models.ProjectToGroup: 'all',
    # sxassay.models.Experiment: 'all',
    # sxassay.models.Target: 'all',
    # **{model: cast(Literal['all'], 'all') for model in apps.get_app_config('sxassay').get_models(True)},
    # **{model: cast(Literal['all'], 'all') for model in apps.get_app_config('sxcm').get_models(True)},
}

# models excluded from auto-import via relationship
excluded_models: set[str | type[Model]] = {
    screenx.models.LoginAttempt,
    screenx.models.LoginVerification,

    sxcm.models.StructureFilter,
    sxcm.models.StructureToStructureFilter,
    sxcm.models.StructureFilterSubset,
    sxcm.models.StructureFilterType,

    # included in init fixtures
    screenx.models.ExternalDB,
    screenx.models.Attribute,
    screenx.models.AttributeType,
    screenx.models.ProjectStatus,
    screenx.models.ProjectType,
    screenx.models.FinancingModel,
}

included_apps = { 'screenx', 'sxassay', 'sxcm' }

def get_related_models(model: type[Model]) -> list[tuple[str, type[Model]]]:
    return [
        (field.name, field.model)
        for field in model._meta.fields
        if isinstance(field, ForeignKey)
    ]
    # if model is sxassay.models.Experiment:
    #     base.append((""))


# def expand_related_fields(config: dict[type[Model], Literal['all'] | Q]):
#     # includes all models directly referenced by the models in `config`
#
#     todo: list[type[Model]] = []
#     for m, q in config.items():
#         todo.append(m)
#         del m, q
#
#     all_models = set()
#     relations = []
#     incoming_relations = defaultdict(set)
#     while todo:
#         m = todo.pop()
#         if m in all_models:
#             continue
#         all_models.add(m)
#         for field, m2 in get_related_models(m):
#             relations.append((m, field, m2))
#             incoming_relations[m2].add(m)
#             todo.append(m2)
#         del m, field, m2
#
#
#     # finalize objects where we include everything anyway
#     result: dict[type[Model], Q] = {}
#     for m, q in config.items():
#         if q == 'all' or len(q.children) == 0:
#             result[m] = Q()
#
#     while True:
#         dependency_free_models = {*all_models}
#         for

def get_querysets() -> dict[type[Model], QuerySet]:
    result: dict[type[Model], QuerySet] = {}
    for model, q in config.items():
        if isinstance(model, str):
            app_label, model_label = model.split('.')
            model = apps.get_model(app_label, model_label)
        if q == 'all' or len(q.children) == 0:
            result[model] = model._base_manager.all()
        else:
            result[model] = model._base_manager.filter(q)

    app_list = defaultdict(list)
    for model in result.keys():
        app_list[model._meta.app_label].append(model)
    order = serializers.sort_dependencies(app_list.items())
    return {
        model: result[model]
        for model in order
    }

class Command(BaseCommand):
    help = (
        "Creates a UI test fixture out of the current database. "
        "Which models and instances are exported is hardcoded in the command"
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--indent",
            type=int,
            help="Specifies the indent level to use when pretty-printing output.",
        )
        parser.add_argument(
            "--database",
            default=DEFAULT_DB_ALIAS,
            choices=tuple(connections),
            help="Nominates a specific database to dump fixtures from. "
            'Defaults to the "default" database.',
        )
        # parser.add_argument(
        #     "-a",
        #     "--all",
        #     action="store_true",
        #     dest="use_base_manager",
        #     help=(
        #         "Use Django's base manager to dump all models stored in the database, "
        #         "including those that would otherwise be filtered or modified by a "
        #         "custom manager."
        #     ),
        # )
        parser.add_argument(
            "-o", "--output", help="Specifies file to which the output is written."
        )

    def handle(self, *app_labels, **options):
        indent = options["indent"]
        using = options["database"]
        output = options["output"]

        if output:
            _, file_ext = os.path.splitext(output)
            compression_formats = {
                ".gz": (gzip.open, {}, output),
            }
            open_method, kwargs, file_path = compression_formats.get(file_ext, (open, {}, output))
            stream = open_method(file_path, "wt", **kwargs)
        else:
            stream = None

        try:
            for model, qs in get_querysets().items():
                qs = qs.using(using).order_by(model._meta.pk.name)
                print(f"Dumping {model._meta.label} ({qs.count()})")
                serializers.serialize(
                    "jsonl",
                    qs.iterator(chunk_size=2048),
                    indent=indent,
                    use_natural_foreign_keys=True,
                    use_natural_primary_keys=False,
                    stream=stream or self.stdout,
                )
        finally:
            if stream:
                stream.close()

