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
        users = []
        for i in range(ratio):
            users.append(User(
                username=fake.user_name() + str(i),
                email=fake.email(),
                password='12345'
            ))
        User.objects.bulk_create(users, batch_size=1000)
        users = list(User.objects.all())
        
        # Профили
        profiles = [Profile(user=u) for u in users]
        Profile.objects.bulk_create(profiles, batch_size=1000)
        
        # Теги
        tags = []
        for i in range(ratio):
            tags.append(Tag(name=fake.word() + str(i)))
        Tag.objects.bulk_create(tags, batch_size=1000, ignore_conflicts=True)
        tags = list(Tag.objects.all())
        
        # Вопросы
        questions = []
        for i in range(ratio * 10):
            q = Question(
                title=fake.sentence()[:255],
                text=fake.text(),
                author=random.choice(users)
            )
            questions.append(q)
        Question.objects.bulk_create(questions, batch_size=1000)
        questions = list(Question.objects.all())
        
        # Теги к вопросам
        for q in questions:
            q.tags.set(random.sample(tags, min(3, len(tags))))
        
        # Ответы
        answers = []
        for i in range(ratio * 100):
            answers.append(Answer(
                question=random.choice(questions),
                author=random.choice(users),
                text=fake.text()
            ))
        Answer.objects.bulk_create(answers, batch_size=5000)
        answers = list(Answer.objects.all())
        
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