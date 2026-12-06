"""Database seeder creating default accounts, 12 recipes, and reviews."""
from pathlib import Path
from typing import Dict, List, Tuple

from src.database.security import hash_secret
from src.domain.entities import Comment, UserRecord
from src.domain.interfaces import (
    ICommentRepository,
    IFavoriteRepository,
    IRecipeReader,
    IRecipeWriter,
    IUserRepository,
)
from src.patterns.builder import RecipeBuilder


def _dish_image(filename: str) -> str:
    """Return relative POSIX-style path to a bundled dish illustration."""
    return (Path("assets") / "dishes" / filename).as_posix()


def seed_database(
    recipe_reader: IRecipeReader,
    recipe_writer: IRecipeWriter,
    user_repo: IUserRepository,
    comment_repo: ICommentRepository,
    favorite_repo: IFavoriteRepository,
) -> None:
    """Populate initial demo users, recipes, comments, and favorites."""
    if recipe_reader.get_all():
        return

    users_map: Dict[str, int] = {}
    default_users: List[Tuple[str, str, str, str, str, str, str]] = [
        (
            "admin",
            "Администратор",
            "admin@recipes.local",
            "admin123",
            "admin",
            "Любимая кухня?",
            "русская",
        ),
        (
            "chef_anna",
            "Анна Смирнова",
            "anna@recipes.local",
            "user123",
            "user",
            "Любимый десерт?",
            "тирамису",
        ),
        (
            "ivan_cook",
            "Иван Петров",
            "ivan@recipes.local",
            "user123",
            "user",
            "Первый питомец?",
            "барсик",
        ),
    ]

    for uname, dname, email, pwd, role, q, ans in default_users:
        existing = user_repo.get_by_username(uname)
        if existing is None:
            pwd_hash, salt = hash_secret(pwd)
            ans_hash, _ = hash_secret(ans.strip().lower(), salt)
            created = user_repo.add_user(
                UserRecord(
                    id=0,
                    username=uname,
                    display_name=dname,
                    email=email,
                    password_hash=pwd_hash,
                    salt=salt,
                    role=role,
                    security_question=q,
                    security_answer_hash=ans_hash,
                    bio="Люблю готовить и делиться проверенными рецептами.",
                )
            )
            users_map[uname] = created.id
        else:
            users_map[uname] = existing.id

    admin_id = users_map["admin"]
    anna_id = users_map["chef_anna"]
    ivan_id = users_map["ivan_cook"]

    seed_recipes = [
        (
            RecipeBuilder()
            .set_title("Борщ классический")
            .set_category("Супы")
            .set_description(
                "Наваристый домашний борщ на говяжьем бульоне со свеклой, "
                "капустой и ароматной чесночной заправкой."
            )
            .set_ingredients([
                "Говядина на кости — 500 г",
                "Свекла — 2 шт.",
                "Капуста белокочанная — 300 г",
                "Картофель — 3 шт.",
                "Морковь — 1 шт.",
                "Лук репчатый — 1 шт.",
                "Томатная паста — 2 ст. л.",
                "Чеснок — 2 зубчика",
                "Соль, перец, лавровый лист — по вкусу",
            ])
            .set_steps([
                "Отварите говядину в 2,5 л воды около 1,5 часов до мягкости.",
                "Нашинкуйте капусту и нарежьте картофель кубиками.",
                "Обжарьте лук и морковь, добавьте тертую свеклу и томатную "
                "пасту, тушите 10 минут.",
                "В кипящий бульон добавьте картофель и капусту, варите "
                "10 минут.",
                "Переложите свекольную зажарку, добавьте специи и чеснок, "
                "томите еще 10 минут.",
            ])
            .set_cook_time(95)
            .set_difficulty("Средняя")
            .set_servings(6)
            .set_image_path(_dish_image("dish_01.png"))
            .set_author_id(admin_id)
            .build()
        ),
        (
            RecipeBuilder()
            .set_title("Том Ям с креветками")
            .set_category("Супы")
            .set_description(
                "Острый тайский суп с кокосовым молоком, тигровыми "
                "креветками, шампиньонами и нотками лайма."
            )
            .set_ingredients([
                "Тигровые креветки — 300 г",
                "Кокосовое молоко — 200 мл",
                "Шампиньоны — 150 г",
                "Помидоры черри — 100 г",
                "Паста Том Ям — 2 ст. л.",
                "Лайм — 1 шт.",
                "Кинза и перец чили — по вкусу",
            ])
            .set_steps([
                "Доведите 600 мл воды или бульона до кипения и растворите "
                "пасту Том Ям.",
                "Добавьте нарезанные шампиньоны и проварите 5 минут.",
                "Влейте кокосовое молоко и добавьте очищенные креветки.",
                "Добавьте половинки черри, сок лайма и свежую кинзу, "
                "снимите с огня.",
            ])
            .set_cook_time(25)
            .set_difficulty("Средняя")
            .set_servings(3)
            .set_image_path(_dish_image("dish_02.png"))
            .set_author_id(admin_id)
            .build()
        ),
        (
            RecipeBuilder()
            .set_title("Сырники с ванилью")
            .set_category("Завтраки")
            .set_description(
                "Нежные творожные сырники с хрустящей золотистой корочкой "
                "и легким ароматом ванили."
            )
            .set_ingredients([
                "Творог 9% — 400 г",
                "Яйцо куриное — 1 шт.",
                "Мука пшеничная — 3 ст. л.",
                "Сахар — 2 ст. л.",
                "Ванильный сахар — 1 ч. л.",
                "Масло для жарки — 2 ст. л.",
            ])
            .set_steps([
                "Разомните творог с яйцом, сахаром и ванилью до однородности.",
                "Вмешайте муку и сформируйте плотные биточки толщиной 1,5 см.",
                "Обжарьте на умеренном огне по 3–4 минуты с каждой стороны.",
                "Подавайте теплыми со сметаной или свежими ягодами.",
            ])
            .set_cook_time(20)
            .set_difficulty("Легкая")
            .set_servings(2)
            .set_image_path(_dish_image("dish_03.png"))
            .set_author_id(anna_id)
            .build()
        ),
        (
            RecipeBuilder()
            .set_title("Паста Карбонара")
            .set_category("Основные блюда")
            .set_description(
                "Итальянская классика со спагетти аль денте, хрустящим "
                "беконом и сливочно-яичным соусом с пармезаном."
            )
            .set_ingredients([
                "Спагетти — 250 г",
                "Бекон или гуанчале — 150 г",
                "Яичные желтки — 3 шт.",
                "Пармезан тертый — 70 г",
                "Чеснок — 1 зубчик",
                "Черный перец — 1 ч. л.",
            ])
            .set_steps([
                "Отварите спагетти в подсоленной воде до состояния аль денте.",
                "Обжарьте нарезанный бекон на сухой сковороде до румяности.",
                "Смешайте желтки, тертый пармезан и свежемолотый перец.",
                "Соедините горячую пасту с беконом вне огня и вмешайте "
                "яичный соус, добавив немного воды от пасты.",
            ])
            .set_cook_time(20)
            .set_difficulty("Легкая")
            .set_servings(2)
            .set_image_path(_dish_image("dish_04.png"))
            .set_author_id(admin_id)
            .build()
        ),
        (
            RecipeBuilder()
            .set_title("Цезарь с курицей")
            .set_category("Салаты")
            .set_description(
                "Хрустящий салат ромэн с обжаренным куриным филе, сухариками, "
                "пармезаном и фирменным соусом."
            )
            .set_ingredients([
                "Куриное филе — 250 г",
                "Салат ромэн — 150 г",
                "Помидоры черри — 100 г",
                "Белый хлеб для сухариков — 80 г",
                "Пармезан — 40 г",
                "Соус Цезарь — 3 ст. л.",
            ])
            .set_steps([
                "Нарежьте хлеб кубиками и подсушите в духовке до хруста.",
                "Обжарьте куриное филе со специями и нарежьте ломтиками.",
                "Порвите листья салата, добавьте соус и перемешайте.",
                "Выложите курицу, черри, сухарики и посыпьте пармезаном.",
            ])
            .set_cook_time(25)
            .set_difficulty("Легкая")
            .set_servings(2)
            .set_image_path(_dish_image("dish_05.png"))
            .set_author_id(ivan_id)
            .build()
        ),
        (
            RecipeBuilder()
            .set_title("Тирамису")
            .set_category("Десерты")
            .set_description(
                "Воздушный итальянский десерт на основе сыра маскарпоне "
                "и печенья савоярди, пропитанного эспрессо."
            )
            .set_ingredients([
                "Сыр маскарпоне — 250 г",
                "Печенье савоярди — 200 г",
                "Сливки 33% — 200 мл",
                "Сахарная пудра — 70 г",
                "Кофе эспрессо — 150 мл",
                "Какао-порошок — 2 ст. л.",
            ])
            .set_steps([
                "Сварите крепкий кофе и полностью остудите.",
                "Взбейте охлажденные сливки с пудрой и аккуратно соедините с "
                "маскарпоне.",
                "Быстро окуните савоярди в кофе и выложите слоями с кремом.",
                "Охлаждайте 4 часа и перед подачей посыпьте какао.",
            ])
            .set_cook_time(35)
            .set_difficulty("Средняя")
            .set_servings(4)
            .set_image_path(_dish_image("dish_06.png"))
            .set_author_id(anna_id)
            .build()
        ),
        (
            RecipeBuilder()
            .set_title("Хачапури по-аджарски")
            .set_category("Выпечка")
            .set_description(
                "Румяная грузинская лодочка из дрожжевого теста с тягучим "
                "сыром сулугуни и золотистым желтком."
            )
            .set_ingredients([
                "Мука пшеничная — 350 г",
                "Теплое молоко — 200 мл",
                "Сухие дрожжи — 5 г",
                "Сыр сулугуни — 300 г",
                "Яйца — 2 шт.",
                "Сливочное масло — 30 г",
            ])
            .set_steps([
                "Замесите дрожжевое тесто на молоке и оставьте на 1 час.",
                "Сформируйте лодочки с бортиками и наполните тертым сулугуни.",
                "Выпекайте при 220 °C около 15 минут до золотистой корочки.",
                "Выложите в центр сырой желток, кусочек масла и верните в "
                "духовку на 2 минуты.",
            ])
            .set_cook_time(75)
            .set_difficulty("Сложная")
            .set_servings(2)
            .set_image_path(_dish_image("dish_07.png"))
            .set_author_id(admin_id)
            .build()
        ),
        (
            RecipeBuilder()
            .set_title("Плов узбекский")
            .set_category("Основные блюда")
            .set_description(
                "Рассыпчатый плов с бараниной, сладкой морковью, нутом, "
                "зирой и целой головкой чеснока."
            )
            .set_ingredients([
                "Баранина — 500 г",
                "Рис длиннозерный — 400 г",
                "Морковь — 400 г",
                "Лук репчатый — 2 шт.",
                "Чеснок — 1 головка",
                "Зира, барбарис, соль — по вкусу",
            ])
            .set_steps([
                "Обжарьте мясо в разогретом масле до золотистой корочки.",
                "Добавьте лук и соломку моркови, обжаривайте до мягкости.",
                "Залейте водой, всыпьте специи и тушите зирвак 25 минут.",
                "Выложите промытый рис, воткните чеснок и готовьте под "
                "крышкой 25 минут на малом огне.",
            ])
            .set_cook_time(85)
            .set_difficulty("Сложная")
            .set_servings(6)
            .set_image_path(_dish_image("dish_08.png"))
            .set_author_id(ivan_id)
            .build()
        ),
        (
            RecipeBuilder()
            .set_title("Шакшука")
            .set_category("Завтраки")
            .set_description(
                "Яркий ближневосточный завтрак: яйца, томленные в пряном "
                "томатном соусе со сладким перцем и зеленью."
            )
            .set_ingredients([
                "Яйца куриные — 4 шт.",
                "Томаты в собственном соку — 300 г",
                "Болгарский перец — 1 шт.",
                "Лук репчатый — 1 шт.",
                "Зира, паприка — по 0,5 ч. л.",
                "Кинза или петрушка — пучок",
            ])
            .set_steps([
                "Обжарьте лук и нарезанный сладкий перец до мягкости.",
                "Добавьте томаты и специи, упаривайте соус 7 минут.",
                "Сделайте углубления, аккуратно вбейте яйца и накройте "
                "крышкой.",
                "Готовьте 5 минут до схватывания белка, посыпьте зеленью.",
            ])
            .set_cook_time(20)
            .set_difficulty("Легкая")
            .set_servings(2)
            .set_image_path(_dish_image("dish_09.png"))
            .set_author_id(anna_id)
            .build()
        ),
        (
            RecipeBuilder()
            .set_title("Чизкейк Нью-Йорк")
            .set_category("Десерты")
            .set_description(
                "Кремовый запеченный чизкейк на песочной основе со вкусом "
                "натуральной ванили и цедрой лимона."
            )
            .set_ingredients([
                "Творожный сыр — 500 г",
                "Песочное печенье — 200 г",
                "Сливочное масло — 80 г",
                "Сливки 33% — 150 мл",
                "Сахар — 120 г",
                "Яйца — 3 шт.",
            ])
            .set_steps([
                "Измельчите печенье с растопленным маслом и утрамбуйте дно.",
                "Смешайте сыр с сахаром, сливками и яйцами без взбивания.",
                "Выпекайте при 150 °C на водяной бане около 65 минут.",
                "Остудите и выдержите в холодильнике не менее 6 часов.",
            ])
            .set_cook_time(90)
            .set_difficulty("Сложная")
            .set_servings(8)
            .set_image_path(_dish_image("dish_10.png"))
            .set_author_id(anna_id)
            .build()
        ),
        (
            RecipeBuilder()
            .set_title("Греческий салат")
            .set_category("Салаты")
            .set_description(
                "Свежие огурцы, спелые томаты, сладкий перец, оливки каламата "
                "и сыр фета с заправкой из оливкового масла и орегано."
            )
            .set_ingredients([
                "Огурцы — 2 шт.",
                "Помидоры — 3 шт.",
                "Перец сладкий — 1 шт.",
                "Сыр фета — 150 г",
                "Оливки без косточек — 80 г",
                "Оливковое масло и орегано — по вкусу",
            ])
            .set_steps([
                "Крупно нарежьте огурцы, помидоры и сладкий перец.",
                "Добавьте полукольца красного лука и целые оливки.",
                "Сверху выложите кубики феты, полейте маслом и посыпьте "
                "орегано.",
            ])
            .set_cook_time(15)
            .set_difficulty("Легкая")
            .set_servings(3)
            .set_image_path(_dish_image("dish_11.png"))
            .set_author_id(ivan_id)
            .build()
        ),
        (
            RecipeBuilder()
            .set_title("Блины на молоке")
            .set_category("Выпечка")
            .set_description(
                "Тонкие кружевные домашние блины на молоке — идеальны со "
                "сметаной, медом или красной рыбой."
            )
            .set_ingredients([
                "Молоко — 500 мл",
                "Мука пшеничная — 200 г",
                "Яйца куриные — 2 шт.",
                "Сахар — 1,5 ст. л.",
                "Масло растительное — 2 ст. л.",
                "Щепотка соли",
            ])
            .set_steps([
                "Взбейте яйца с сахаром и солью, влейте половину молока.",
                "Всыпьте просеянную муку, размешайте без комочков и добавьте "
                "остальное молоко и масло.",
                "Выпекайте тонкие блины на разогретой сковороде по 40 секунд.",
            ])
            .set_cook_time(30)
            .set_difficulty("Легкая")
            .set_servings(4)
            .set_image_path(_dish_image("dish_12.png"))
            .set_author_id(anna_id)
            .build()
        ),
    ]

    created_ids: List[int] = []
    for recipe in seed_recipes:
        saved = recipe_writer.add_recipe(recipe)
        created_ids.append(saved.id)

    initial_comments = [
        (
            created_ids[0],
            anna_id,
            "Анна Смирнова",
            "Очень насыщенный бульон! Чеснок в конце делает вкус идеальным.",
            5,
        ),
        (
            created_ids[0],
            ivan_id,
            "Иван Петров",
            "Готовил на выходных — вся семья в восторге.",
            5,
        ),
        (
            created_ids[1],
            anna_id,
            "Анна Смирнова",
            "Отличный баланс остроты и сливочности кокосового молока.",
            5,
        ),
        (
            created_ids[2],
            ivan_id,
            "Иван Петров",
            "Сырники не распадаются и получаются очень пышными.",
            5,
        ),
        (
            created_ids[3],
            anna_id,
            "Анна Смирнова",
            "Соус получился шелковистым, главное не перегреть сковороду.",
            4,
        ),
        (
            created_ids[5],
            ivan_id,
            "Иван Петров",
            "Нежнее чем в кондитерской!",
            5,
        ),
        (
            created_ids[6],
            anna_id,
            "Анна Смирнова",
            "Сыра много, тесто мягкое — лучший рецепт хачапури.",
            5,
        ),
        (
            created_ids[8],
            ivan_id,
            "Иван Петров",
            "Быстрый и сытный завтрак за 20 минут.",
            4,
        ),
        (
            created_ids[9],
            ivan_id,
            "Иван Петров",
            "Идеальная плотная текстура без трещин.",
            5,
        ),
    ]
    for rid, uid, author, text, rating in initial_comments:
        comment_repo.add_comment(
            Comment(
                id=0,
                recipe_id=rid,
                user_id=uid,
                author_name=author,
                text=text,
                rating=rating,
            )
        )

    favorite_repo.add_favorite(anna_id, created_ids[0])
    favorite_repo.add_favorite(anna_id, created_ids[5])
    favorite_repo.add_favorite(ivan_id, created_ids[3])
    favorite_repo.add_favorite(ivan_id, created_ids[7])
