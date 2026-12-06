"""Authentication, registration, recovery, and profile management."""
from typing import Optional

from src.database.security import hash_secret, verify_secret
from src.domain.entities import User, UserRecord
from src.domain.interfaces import IUserRepository
from src.patterns.factory import UserFactory
from src.patterns.observer import EventBus, EventType


class AuthService:
    """Handles user session state, credentials, and profile updates."""

    def __init__(
        self,
        user_repo: IUserRepository,
        event_bus: Optional[EventBus] = None,
    ) -> None:
        self._user_repo = user_repo
        self._event_bus = event_bus
        self._current_user: User = UserFactory.create_guest()

    @property
    def current_user(self) -> User:
        """Return currently active domain User (Guest if unauthenticated)."""
        return self._current_user

    def _emit_user_changed(self) -> None:
        if self._event_bus is not None:
            self._event_bus.notify(EventType.USER_CHANGED)

    def get_current_record(self) -> Optional[UserRecord]:
        """Return persistent record for logged-in user, or None for Guest."""
        if self._current_user.id is None:
            return None
        return self._user_repo.get_user_by_id(self._current_user.id)

    def login(self, username: str, password: str) -> User:
        """Authenticate a user and establish active session."""
        cleaned_name = username.strip()
        if not cleaned_name or not password:
            raise ValueError("Введите логин и пароль.")

        record = self._user_repo.get_by_username(cleaned_name)
        if record is None or not verify_secret(
            password, record.password_hash, record.salt
        ):
            raise ValueError("Неверный логин или пароль.")

        if record.is_blocked:
            raise PermissionError(
                "Учетная запись заблокирована администратором."
            )

        self._current_user = UserFactory.from_record(record)
        self._emit_user_changed()
        return self._current_user

    def logout(self) -> User:
        """Terminate active session and switch back to Guest."""
        self._current_user = UserFactory.create_guest()
        self._emit_user_changed()
        return self._current_user

    def register(
        self,
        username: str,
        display_name: str,
        email: str,
        password: str,
        security_question: str,
        security_answer: str,
    ) -> User:
        """Register a new standard user and log them in."""
        uname = username.strip()
        dname = display_name.strip()
        mail = email.strip()
        question = security_question.strip()
        answer = security_answer.strip().lower()

        if len(uname) < 3:
            raise ValueError("Логин должен содержать минимум 3 символа.")
        if not dname:
            raise ValueError("Укажите отображаемое имя.")
        if len(password) < 4:
            raise ValueError("Пароль должен содержать минимум 4 символа.")
        if not question or not answer:
            raise ValueError(
                "Заполните контрольный вопрос и ответ для восстановления."
            )
        if self._user_repo.get_by_username(uname) is not None:
            raise ValueError("Пользователь с таким логином уже существует.")

        pwd_hash, salt = hash_secret(password)
        ans_hash, _ = hash_secret(answer, salt)
        record = self._user_repo.add_user(
            UserRecord(
                id=0,
                username=uname,
                display_name=dname,
                email=mail,
                password_hash=pwd_hash,
                salt=salt,
                role="user",
                security_question=question,
                security_answer_hash=ans_hash,
                bio="",
            )
        )
        self._current_user = UserFactory.from_record(record)
        self._emit_user_changed()
        return self._current_user

    def get_security_question(self, username: str) -> str:
        """Fetch stored recovery question for a username."""
        record = self._user_repo.get_by_username(username.strip())
        if record is None:
            raise ValueError("Пользователь с таким логином не найден.")
        if not record.security_question:
            raise ValueError("Для аккаунта не задан контрольный вопрос.")
        return record.security_question

    def recover_password(
        self,
        username: str,
        security_answer: str,
        new_password: str,
    ) -> None:
        """Reset password after verifying the security question answer."""
        record = self._user_repo.get_by_username(username.strip())
        if record is None:
            raise ValueError("Пользователь с таким логином не найден.")
        if len(new_password) < 4:
            raise ValueError(
                "Новый пароль должен содержать минимум 4 символа."
            )
        cleaned_ans = security_answer.strip().lower()
        if not verify_secret(
            cleaned_ans, record.security_answer_hash, record.salt
        ):
            raise ValueError("Неверный ответ на контрольный вопрос.")

        new_hash, _ = hash_secret(new_password, record.salt)
        record.password_hash = new_hash
        self._user_repo.update_user(record)

    def update_profile(
        self,
        display_name: str,
        email: str,
        bio: str,
        new_password: str = "",
    ) -> User:
        """Update profile fields for the currently authenticated user."""
        if not self._current_user.can_edit_profile():
            raise PermissionError(
                "Редактирование профиля доступно только авторизованным."
            )
        record = self.get_current_record()
        if record is None:
            raise ValueError("Профиль пользователя не найден.")
        cleaned_name = display_name.strip()
        if not cleaned_name:
            raise ValueError("Отображаемое имя не может быть пустым.")
        if new_password:
            if len(new_password) < 4:
                raise ValueError(
                    "Новый пароль должен содержать минимум 4 символа."
                )
            new_hash, _ = hash_secret(new_password, record.salt)
            record.password_hash = new_hash

        record.display_name = cleaned_name
        record.email = email.strip()
        record.bio = bio.strip()
        self._user_repo.update_user(record)
        self._current_user = UserFactory.from_record(record)
        self._emit_user_changed()
        return self._current_user
