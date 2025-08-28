class MissingTitleException(Exception):
    def __init__(self, details, *args: object) -> None:
        super().__init__(*args)
        self.details = details
    def __str__(self) -> str:
        return super().__str__()

class MissingTableException(Exception):
    def __init__(self, details, *args: object) -> None:
        super().__init__(*args)
        self.details = details
    def __str__(self) -> str:
        return super().__str__()

class MissingMetadataException(Exception):
    def __init__(self, details, *args: object) -> None:
        super().__init__(*args)
        self.details = details
    def __str__(self) -> str:
        return super().__str__()
    
class MetadataException(Exception):
    def __init__(self, details, *args: object) -> None:
        super().__init__(*args)
        self.details = details
    def __str__(self) -> str:
        return super().__str__()
    
class DataIntegrityTypeException(Exception):
    def __init__(self, details, *args: object) -> None:
        super().__init__(*args)
        self.details = details
    def __str__(self) -> str:
        return super().__str__()
    
class DataIntegrityLengthException(Exception):
    def __init__(self, details, *args: object) -> None:
        super().__init__(*args)
        self.details = details
    def __str__(self) -> str:
        return super().__str__()

class DataIntegrityNullException(Exception):
    def __init__(self, details, *args: object) -> None:
        super().__init__(*args)
        self.details = details
    def __str__(self) -> str:
        return super().__str__()

class ForeignKeyException(Exception):
    def __init__(self, details, *args: object) -> None:
        super().__init__(*args)
        self.details = details
    def __str__(self) -> str:
        return super().__str__()

class PrimaryKeyException(Exception):
    def __init__(self, details, *args: object) -> None:
        super().__init__(*args)
        self.details = details
    def __str__(self) -> str:
        return super().__str__()

class FailedWriteException(Exception):
    def __init__(self, details, *args: object) -> None:
        super().__init__(*args)
        self.details = details
    def __str__(self) -> str:
        return super().__str__()
    
class MissingColumnException(Exception):
    def __init__(self, details, *args: object) -> None:
        super().__init__(*args)
        self.details = details

    def __str__(self) -> str:
        return super().__str__()