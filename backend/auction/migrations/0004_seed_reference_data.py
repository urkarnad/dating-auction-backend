from django.db import migrations

# Faculties and educational programmes (bachelor + master, merged) as listed on
# https://vstup.ukma.edu.ua/education-programs, December 2026.
FACULTIES = {
    "Факультет гуманітарних наук": [
        "Історія",
        "Археологія",
        "Філософія",
        "Англійська мова та українська мова",
        "Мова, література, компаративістика",
        "Культурологія",
        "Юдаїка",
        "Українська мова, компаративістика і психолінгвістика",
        "Мови (англійська й українська) та комунікація",
        "Теорія, історія літератури та компаративістика",
        "Могилянські культурологічні студії",
    ],
    "Факультет економічних наук": [
        "Економіка",
        "Фінанси, банківська справа та страхування",
        "Менеджмент",
        "Маркетинг",
        "Міжнародний бізнес",
        "Розвиток бізнесу: управління та консалтинг",
    ],
    "Факультет інформатики": [
        "Прикладна математика",
        "Аналітика великих даних",
        "Інженерія програмного забезпечення",
        "Комп’ютерні науки",
        "Аналіз вразливостей інформаційних систем",
        "Автоматизація, комп’ютерно-інтегровані технології та робототехніка",
    ],
    "Факультет міжнародних відносин і врядування": [
        "Міжнародні відносини, суспільні комунікації та регіональні студії",
        "Суспільне і приватне врядування",
        "Російські студії: виклики міжнародній безпеці",
        "Суспільна політика і врядування",
    ],
    "Факультет охорони здоров’я, соціальної роботи і психології": [
        "Психологія",
        "Соціальна робота",
        "Громадське здоров’я",
        "Менеджмент в охороні здоров’я",
        "Медицина",
    ],
    "Факультет правничих наук": [
        "Право",
    ],
    "Факультет природничих наук": [
        "Біологія та біотехнологія",
        "Екологія",
        "Хімія",
        "Фізика ракетних і аерокосмічних систем",
        "Лабораторна діагностика біологічних систем",
        "Молекулярна біологія",
        "Екологія та охорона навколишнього середовища",
        "Фізика та моделювання аеродинамічних систем",
    ],
    "Факультет соціальних наук і соціальних технологій": [
        "Політологія",
        "Соціологія",
        "Зв’язки з громадськістю",
        "Антикорупційні студії",
        "Журналістика",
    ],
    "Києво-Могилянська школа професійної та неперервної освіти": [
        "Політичне лідерство та економічна дипломатія",
        "Економічна дипломатія і GR-політики",
        "Політика врядування в місті",
        "Управління освітою",
    ],
    "Центр Liberal Arts Studies": [
        "Могилянський Тривіум: міждисциплінарна програма Liberal Arts and Sciences",
    ],
}

YEARS = [
    "1",
    "2",
    "3",
    "4",
    "1-МП",
    "2-МП",
]

ROLES = ["Студент/ка", "Аспірант/ка", "Випускник/ця", "Викладач/ка"]

# Gender.gender is limited to 11 characters.
GENDERS = ["Жіноча", "Чоловіча", "Інша"]


def seed(apps, schema_editor):
    """Fill only the tables that are empty, so lists already maintained through
    the admin panel are left alone."""
    Faculty = apps.get_model("auction", "Faculty")
    Major = apps.get_model("auction", "Major")
    Role = apps.get_model("auction", "Role")
    Year = apps.get_model("user", "Year")
    Gender = apps.get_model("user", "Gender")

    if not Faculty.objects.exists():
        for faculty_name, majors in FACULTIES.items():
            faculty = Faculty.objects.create(name=faculty_name)
            Major.objects.bulk_create(
                Major(name=name, faculty=faculty) for name in majors
            )

    if not Role.objects.exists():
        Role.objects.bulk_create(Role(name=name) for name in ROLES)
    if not Year.objects.exists():
        Year.objects.bulk_create(Year(year=year) for year in YEARS)
    if not Gender.objects.exists():
        Gender.objects.bulk_create(Gender(gender=gender) for gender in GENDERS)


class Migration(migrations.Migration):

    dependencies = [
        ("auction", "0003_lot_background_image_lot_theme"),
        ("user", "0004_alter_customuser_profile_pic_and_more"),
    ]

    operations = [
        # Reversing is a no-op: users may already reference these rows.
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
