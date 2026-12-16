class ProjectError(Exception):
    pass


class NoAvailableFoldersError(ProjectError):
    pass

class InvalidTemplateOptionError(ProjectError):
    pass
