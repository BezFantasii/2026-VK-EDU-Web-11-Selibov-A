from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from questions.models import Profile, Question, Answer, Tag, QuestionLike, AnswerLike
from faker import Faker
import random

fake = Faker('ru_RU')


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument('ratio', type=int)

    def handle(self, *args, **options):
        ratio = options['ratio']
        
        # Пользователи
        usernames = []
        users = []
        for i in range(ratio):
            username = fake.user_name() + str(i)
            usernames.append(username)
            users.append(User(
                username=username,
                email=fake.email(),
                password='12345'
            ))
        User.objects.bulk_create(users, batch_size=1000)
        # Вместо all() фильтруем только созданных пользователей
        users = list(User.objects.filter(username__in=usernames))
        
        # Профили
        profiles = [Profile(user=u) for u in users]
        Profile.objects.bulk_create(profiles, batch_size=1000)
        
        # Теги
        tag_names = []
        tags = []
        for i in range(ratio):
            name = fake.word() + str(i)
            tag_names.append(name)
            tags.append(Tag(name=name))
        Tag.objects.bulk_create(tags, batch_size=1000, ignore_conflicts=True)
        tags = list(Tag.objects.filter(name__in=tag_names))
        
        # Вопросы с рейтингом
        questions = []
        for i in range(ratio * 10):
            q = Question(
                title=fake.sentence()[:255],
                text=fake.text(),
                author=random.choice(users),
                rating=random.randint(0, 100)  # Добавляем случайный рейтинг
            )
            questions.append(q)
        Question.objects.bulk_create(questions, batch_size=1000)
        # Загружаем вопросы с оптимизацией
        questions = list(Question.objects.select_related('author').all()[:ratio * 10])
        
        # Теги к вопросам (оптимизированно)
        # Создаем список связей через промежуточную таблицу
        question_tags = []
        for q in questions:
            selected_tags = random.sample(tags, min(3, len(tags)))
            for tag in selected_tags:
                question_tags.append(q.tags.through(question=q, tag=tag))
        
        # Bulk создаем все связи сразу
        if question_tags:
            Question.tags.through.objects.bulk_create(question_tags, batch_size=5000, ignore_conflicts=True)
        
        # Ответы
        answers = []
        for i in range(ratio * 100):
            answers.append(Answer(
                question=random.choice(questions),
                author=random.choice(users),
                text=fake.text()
            ))
        Answer.objects.bulk_create(answers, batch_size=5000)
        answers = list(Answer.objects.select_related('author', 'question').all()[:ratio * 100])
        
        # Лайки вопросов
        likes = []
        used = set()
        for i in range(ratio * 100):
            u = random.choice(users)
            q = random.choice(questions)
            if (u.id, q.id) not in used:
                used.add((u.id, q.id))
                likes.append(QuestionLike(user=u, question=q))
        QuestionLike.objects.bulk_create(likes, batch_size=5000, ignore_conflicts=True)
        
        # Лайки ответов
        likes = []
        used = set()
        for i in range(ratio * 100):
            u = random.choice(users)
            a = random.choice(answers)
            if (u.id, a.id) not in used:
                used.add((u.id, a.id))
                likes.append(AnswerLike(user=u, answer=a))
        AnswerLike.objects.bulk_create(likes, batch_size=5000, ignore_conflicts=True)
        
        self.stdout.write(self.style.SUCCESS('Готово!'))