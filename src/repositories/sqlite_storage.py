"""SQLite repository implementation (Repository pattern, ISP, DIP)."""
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from src.domain.entities import Comment, Recipe, UserRecord
from src.domain.interfaces import (
    ICommentRepository,
    IFavoriteRepository,
    IRecipeReader,
    IRecipeWriter,
    IUserRepository,
)


class SQLiteStorage(
    IRecipeReader,
    IRecipeWriter,
    ICommentRepository,
    IUserRepository,
    IFavoriteRepository,
):
    """Persistent SQLite3 backend implementing all domain repository ports."""

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON;")
        self._create_schema()

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        self._conn.close()

    def _create_schema(self) -> None:
        """Create normalized database tables and indexes if absent."""
        with self._conn:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    display_name TEXT NOT NULL,
                    email TEXT NOT NULL DEFAULT '',
                    password_hash TEXT NOT NULL,
                    salt TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'user',
                    security_question TEXT NOT NULL DEFAULT '',
                    security_answer_hash TEXT NOT NULL DEFAULT '',
                    bio TEXT NOT NULL DEFAULT '',
                    is_blocked INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS recipes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    ingredients_json TEXT NOT NULL,
                    steps_json TEXT NOT NULL,
                    cook_time_minutes INTEGER NOT NULL DEFAULT 30,
                    difficulty TEXT NOT NULL DEFAULT 'Средняя',
                    servings INTEGER NOT NULL DEFAULT 2,
                    image_path TEXT NOT NULL DEFAULT '',
                    rating REAL NOT NULL DEFAULT 0.0,
                    ratings_count INTEGER NOT NULL DEFAULT 0,
                    author_id INTEGER,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (author_id) REFERENCES users(id)
                        ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS comments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recipe_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    author_name TEXT NOT NULL,
                    text TEXT NOT NULL,
                    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (recipe_id) REFERENCES recipes(id)
                        ON DELETE CASCADE,
                    FOREIGN KEY (user_id) REFERENCES users(id)
                        ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS favorites (
                    user_id INTEGER NOT NULL,
                    recipe_id INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (user_id, recipe_id),
                    FOREIGN KEY (user_id) REFERENCES users(id)
                        ON DELETE CASCADE,
                    FOREIGN KEY (recipe_id) REFERENCES recipes(id)
                        ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_recipes_category
                    ON recipes(category);
                CREATE INDEX IF NOT EXISTS idx_comments_recipe
                    ON comments(recipe_id);
                """
            )

    @staticmethod
    def _now_iso() -> str:
        """Return formatted current timestamp."""
        return datetime.now().strftime("%Y-%m-%d %H:%M")

    @staticmethod
    def _row_to_recipe(row: sqlite3.Row) -> Recipe:
        """Map a database row into a Recipe entity."""
        return Recipe(
            id=int(row["id"]),
            title=row["title"],
            category=row["category"],
            description=row["description"],
            ingredients=json.loads(row["ingredients_json"]),
            steps=json.loads(row["steps_json"]),
            cook_time_minutes=int(row["cook_time_minutes"]),
            difficulty=row["difficulty"],
            servings=int(row["servings"]),
            image_path=row["image_path"],
            rating=float(row["rating"]),
            ratings_count=int(row["ratings_count"]),
            author_id=row["author_id"],
            created_at=row["created_at"],
        )

    @staticmethod
    def _row_to_comment(row: sqlite3.Row) -> Comment:
        """Map a database row into a Comment entity."""
        return Comment(
            id=int(row["id"]),
            recipe_id=int(row["recipe_id"]),
            user_id=int(row["user_id"]),
            author_name=row["author_name"],
            text=row["text"],
            rating=int(row["rating"]),
            created_at=row["created_at"],
        )

    @staticmethod
    def _row_to_user(row: sqlite3.Row) -> UserRecord:
        """Map a database row into a UserRecord entity."""
        return UserRecord(
            id=int(row["id"]),
            username=row["username"],
            display_name=row["display_name"],
            email=row["email"],
            password_hash=row["password_hash"],
            salt=row["salt"],
            role=row["role"],
            security_question=row["security_question"],
            security_answer_hash=row["security_answer_hash"],
            bio=row["bio"],
            is_blocked=bool(row["is_blocked"]),
            created_at=row["created_at"],
        )

    def get_all(self) -> List[Recipe]:
        """Return all recipes ordered by ID."""
        rows = self._conn.execute(
            "SELECT * FROM recipes ORDER BY id ASC"
        ).fetchall()
        return [self._row_to_recipe(row) for row in rows]

    def get_by_id(self, recipe_id: int) -> Optional[Recipe]:
        """Return a single recipe by ID, or None if not found."""
        row = self._conn.execute(
            "SELECT * FROM recipes WHERE id = ?",
            (recipe_id,),
        ).fetchone()
        return self._row_to_recipe(row) if row is not None else None

    def search_by_title(self, query: str) -> List[Recipe]:
        """Return recipes whose title matches query case-insensitively."""
        lowered = query.strip().lower()
        return [
            recipe
            for recipe in self.get_all()
            if lowered in recipe.title.lower()
        ]

    def add_recipe(self, recipe: Recipe) -> Recipe:
        """Insert a new recipe and return it with assigned database ID."""
        created_at = recipe.created_at or self._now_iso()
        with self._conn:
            cursor = self._conn.execute(
                """
                INSERT INTO recipes (
                    title, category, description, ingredients_json,
                    steps_json, cook_time_minutes, difficulty, servings,
                    image_path, rating, ratings_count, author_id, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    recipe.title,
                    recipe.category,
                    recipe.description,
                    json.dumps(recipe.ingredients, ensure_ascii=False),
                    json.dumps(recipe.steps, ensure_ascii=False),
                    recipe.cook_time_minutes,
                    recipe.difficulty,
                    recipe.servings,
                    recipe.image_path,
                    recipe.rating,
                    recipe.ratings_count,
                    recipe.author_id,
                    created_at,
                ),
            )
        recipe.id = int(cursor.lastrowid)
        recipe.created_at = created_at
        return recipe

    def update_recipe(self, recipe: Recipe) -> None:
        """Update editable fields of an existing recipe."""
        with self._conn:
            self._conn.execute(
                """
                UPDATE recipes
                SET title = ?, category = ?, description = ?,
                    ingredients_json = ?, steps_json = ?,
                    cook_time_minutes = ?, difficulty = ?, servings = ?,
                    image_path = ?
                WHERE id = ?
                """,
                (
                    recipe.title,
                    recipe.category,
                    recipe.description,
                    json.dumps(recipe.ingredients, ensure_ascii=False),
                    json.dumps(recipe.steps, ensure_ascii=False),
                    recipe.cook_time_minutes,
                    recipe.difficulty,
                    recipe.servings,
                    recipe.image_path,
                    recipe.id,
                ),
            )

    def delete_recipe(self, recipe_id: int) -> None:
        """Delete a recipe by ID (cascades comments and favorites)."""
        with self._conn:
            self._conn.execute(
                "DELETE FROM recipes WHERE id = ?",
                (recipe_id,),
            )

    def _recalculate_rating(self, recipe_id: int) -> None:
        """Recompute average rating and review count for a recipe."""
        row = self._conn.execute(
            """
            SELECT COUNT(*) AS cnt, COALESCE(AVG(rating), 0.0) AS avg_rating
            FROM comments
            WHERE recipe_id = ?
            """,
            (recipe_id,),
        ).fetchone()
        avg_val = round(float(row["avg_rating"]), 2)
        cnt_val = int(row["cnt"])
        self._conn.execute(
            """
            UPDATE recipes
            SET rating = ?, ratings_count = ?
            WHERE id = ?
            """,
            (avg_val, cnt_val, recipe_id),
        )

    def get_by_recipe(self, recipe_id: int) -> List[Comment]:
        """Return comments for a recipe ordered newest-first."""
        rows = self._conn.execute(
            "SELECT * FROM comments WHERE recipe_id = ? ORDER BY id DESC",
            (recipe_id,),
        ).fetchall()
        return [self._row_to_comment(row) for row in rows]

    def get_all_comments(self) -> List[Comment]:
        """Return all comments ordered newest-first for moderation."""
        rows = self._conn.execute(
            "SELECT * FROM comments ORDER BY id DESC"
        ).fetchall()
        return [self._row_to_comment(row) for row in rows]

    def add_comment(self, comment: Comment) -> Comment:
        """Insert a comment and update the parent recipe's rating."""
        created_at = comment.created_at or self._now_iso()
        with self._conn:
            cursor = self._conn.execute(
                """
                INSERT INTO comments (
                    recipe_id, user_id, author_name, text, rating, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    comment.recipe_id,
                    comment.user_id,
                    comment.author_name,
                    comment.text,
                    comment.rating,
                    created_at,
                ),
            )
            self._recalculate_rating(comment.recipe_id)
        comment.id = int(cursor.lastrowid)
        comment.created_at = created_at
        return comment

    def delete_comment(self, comment_id: int) -> None:
        """Delete a comment and update the parent recipe's rating."""
        row = self._conn.execute(
            "SELECT recipe_id FROM comments WHERE id = ?",
            (comment_id,),
        ).fetchone()
        if row is None:
            return
        recipe_id = int(row["recipe_id"])
        with self._conn:
            self._conn.execute(
                "DELETE FROM comments WHERE id = ?",
                (comment_id,),
            )
            self._recalculate_rating(recipe_id)

    def get_by_username(self, username: str) -> Optional[UserRecord]:
        """Find user record by exact username."""
        row = self._conn.execute(
            "SELECT * FROM users WHERE LOWER(username) = LOWER(?)",
            (username.strip(),),
        ).fetchone()
        return self._row_to_user(row) if row is not None else None

    def get_user_by_id(self, user_id: int) -> Optional[UserRecord]:
        """Find user record by ID."""
        row = self._conn.execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return self._row_to_user(row) if row is not None else None

    def get_all_users(self) -> List[UserRecord]:
        """Return all users ordered by ID."""
        rows = self._conn.execute(
            "SELECT * FROM users ORDER BY id ASC"
        ).fetchall()
        return [self._row_to_user(row) for row in rows]

    def add_user(self, user: UserRecord) -> UserRecord:
        """Insert a new user record and return it with assigned ID."""
        created_at = user.created_at or self._now_iso()
        with self._conn:
            cursor = self._conn.execute(
                """
                INSERT INTO users (
                    username, display_name, email, password_hash, salt,
                    role, security_question, security_answer_hash,
                    bio, is_blocked, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user.username.strip(),
                    user.display_name.strip(),
                    user.email.strip(),
                    user.password_hash,
                    user.salt,
                    user.role,
                    user.security_question,
                    user.security_answer_hash,
                    user.bio,
                    int(user.is_blocked),
                    created_at,
                ),
            )
        user.id = int(cursor.lastrowid)
        user.created_at = created_at
        return user

    def update_user(self, user: UserRecord) -> None:
        """Update user profile, credentials, or blocked status."""
        with self._conn:
            self._conn.execute(
                """
                UPDATE users
                SET display_name = ?, email = ?, password_hash = ?, salt = ?,
                    role = ?, security_question = ?, security_answer_hash = ?,
                    bio = ?, is_blocked = ?
                WHERE id = ?
                """,
                (
                    user.display_name,
                    user.email,
                    user.password_hash,
                    user.salt,
                    user.role,
                    user.security_question,
                    user.security_answer_hash,
                    user.bio,
                    int(user.is_blocked),
                    user.id,
                ),
            )

    def add_favorite(self, user_id: int, recipe_id: int) -> None:
        """Link a recipe to user favorites (idempotent)."""
        with self._conn:
            self._conn.execute(
                """
                INSERT OR IGNORE INTO favorites
                    (user_id, recipe_id, created_at)
                VALUES (?, ?, ?)
                """,
                (user_id, recipe_id, self._now_iso()),
            )

    def remove_favorite(self, user_id: int, recipe_id: int) -> None:
        """Remove a recipe from user favorites."""
        with self._conn:
            self._conn.execute(
                "DELETE FROM favorites "
                "WHERE user_id = ? AND recipe_id = ?",
                (user_id, recipe_id),
            )

    def is_favorite(self, user_id: int, recipe_id: int) -> bool:
        """Check if a recipe is marked favorite by the user."""
        row = self._conn.execute(
            "SELECT 1 FROM favorites WHERE user_id = ? AND recipe_id = ?",
            (user_id, recipe_id),
        ).fetchone()
        return row is not None

    def get_favorite_ids(self, user_id: int) -> List[int]:
        """Return ordered list of recipe IDs favored by the user."""
        rows = self._conn.execute(
            """
            SELECT recipe_id FROM favorites
            WHERE user_id = ?
            ORDER BY created_at DESC
            """,
            (user_id,),
        ).fetchall()
        return [int(row["recipe_id"]) for row in rows]
