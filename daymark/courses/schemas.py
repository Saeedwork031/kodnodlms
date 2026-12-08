from typing import Literal

from pydantic import Field

from daymark.core.schemas import Command


class CourseCommand(Command):
    school_class: str
    title: str = Field(min_length=3, max_length=120)
    introduction: str = Field(min_length=10, max_length=500)
    description: str = Field(min_length=10, max_length=10000)
    sequence_required: bool = True


class OutlineCommand(Command):
    course_link: str
    expected_revision: int = Field(ge=1)
    kind: Literal["Chapter", "Lesson"]
    chapter: str | None = None
    title: str = Field(min_length=2, max_length=120)
    body: str = Field(default="", max_length=50000)


class PublishCommand(Command):
    course_link: str
    expected_revision: int = Field(ge=1)
    published: bool


class SyncCommand(Command):
    course_link: str


class ProgressCommand(Command):
    course_link: str
    lesson: str
