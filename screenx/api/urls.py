from . import viewsets


register = [
    ('users', viewsets.UserViewSet, 'User'),
    ('organizations', viewsets.OrganizationViewSet, 'Organization'),
    ('ontologies', viewsets.OntologiesViewSet, 'Ontology'),
    ('attachments', viewsets.AttachmentViewSet, 'Attachment'),
    ('projects', viewsets.ProjectViewSet, 'Project'),
    ('contenttypes', viewsets.ContentTypeViewSet, 'ContentType'),
]
