from screenx.models import User, Timestamps
from rest_framework import serializers
from sxassay.models import Project, Experiment, ExperimentStage, ProjectState, ProjectType, FinancingPolicy
from sxcm.models import Plate

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'fullname', 'first_name', 'last_name',
                  'is_staff', 'is_superuser', 'is_active',
                  'last_login', 'date_joined']


class ScreenXSerializer(serializers.ModelSerializer):
    class Meta:
        fields = ["id", "_label"]

    _label = serializers.CharField(source='__str__', read_only=True)

class TimestampSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        fields = ScreenXSerializer.Meta.fields + ["created", "modified"]


class ProjectSerializer(TimestampSerializer):
    class Meta(TimestampSerializer.Meta):
        model = Project


class PlateSerializer(TimestampSerializer):
    class Meta(TimestampSerializer.Meta):
        model = Plate

class ExperimentSerializer(TimestampSerializer):
    class Meta(TimestampSerializer.Meta):
        model = Experiment


class ProjectTypeSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        fields = ScreenXSerializer.Meta.fields + ["name", "description", "prefix"]
        model = ProjectType


class ProjectStateSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        fields = ScreenXSerializer.Meta.fields + ["name", "description"]
        model = ProjectState

class FinancingPolicySerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        fields = ScreenXSerializer.Meta.fields + ["name", "description"]
        model = FinancingPolicy
