class DataResource:
    def __init__(self, resource_id: int|str, book_id: int|str, tag: str, category: int|str, subcategory: int|str, data:dict):
        self.resource_id = resource_id
        self.book_id = book_id
        self.tag = tag
        self.data = data
        self.category = category
        self.subcategory = subcategory
        self.text = []  # List to hold associated DataText objects
        
    def __str__(self):
        return f"DataResource(resource_id={self.resource_id}, book_id={self.book_id}, tag={self.tag}, category={self.category}, subcategory={self.subcategory}, data={self.data})"

class DataText:
    def __init__(
        self,
        resource_id: int,
        language_id: int | str,
        name: str,
        description: dict[str, str],
    ):
        self.resource_id = resource_id
        self.language_id = language_id
        self.name = name
        self.description = description
