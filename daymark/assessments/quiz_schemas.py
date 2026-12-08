from pydantic import Field, model_validator

from daymark.core.schemas import Command, Input


class QuestionCommand(Command):
    course_link: str
    prompt: str = Field(min_length=3, max_length=10000)
    options: list[str] = Field(min_length=2, max_length=10)
    correct_options: list[int] = Field(min_length=1, max_length=10)
    marks: int = Field(ge=1, le=100)

    @model_validator(mode="after")
    def valid_options(self):
        if any(not v.strip() or len(v) > 500 for v in self.options) or len(
            set(v.strip().casefold() for v in self.options)
        ) != len(self.options):
            raise ValueError("Answer options must be distinct nonempty text, up to 500 characters.")
        if len(set(self.correct_options)) != len(self.correct_options) or any(
            v < 1 or v > len(self.options) for v in self.correct_options
        ):
            raise ValueError("Choose valid distinct correct option numbers.")
        return self


class QuizCommand(Command):
    course_link: str
    lesson: str
    title: str = Field(min_length=2, max_length=120)
    questions: list[str] = Field(min_length=1, max_length=50)
    duration_seconds: int = Field(ge=60, le=7200)
    max_attempts: int = Field(ge=1, le=10)
    passing_percent: int = Field(ge=1, le=100)


class QuizPublishCommand(Command):
    quiz_link: str
    expected_revision: int = Field(ge=1)


class StartCommand(Command):
    quiz_link: str


class Answer(Input):
    question: str
    selected: list[int] = Field(default_factory=list, max_length=10)


class AttemptCommand(Command):
    attempt: str
    expected_revision: int = Field(ge=1)
    answers: list[Answer] = Field(default_factory=list, max_length=50)
