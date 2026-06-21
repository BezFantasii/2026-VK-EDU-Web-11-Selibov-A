from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.contrib.postgres.search import SearchVector, SearchQuery, SearchRank
from django.contrib.postgres.indexes import GinIndex

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField("Аватар", upload_to='avatars/', blank=True, null=True)

    class Meta:
        verbose_name = 'Профиль'
        verbose_name_plural = 'Профили'

    def __str__(self):
        return f"Профиль {self.user.username}"


class Tag(models.Model):
    name = models.CharField("Название тега", max_length=50, unique=True)

    class Meta:
        verbose_name = 'Тег'
        verbose_name_plural = 'Теги'

    def __str__(self):
        return self.name


class QuestionQuerySet(models.QuerySet):
    """Инкапсулирует логику фильтрации и оптимизации запросов"""
    
    def with_optimizations(self):
        return self.select_related('author').prefetch_related('tags')

    def new(self):
        return self.order_by('-created_at')

    def hot(self):
        return self.order_by('-rating')

    def by_tag(self, tag_obj):
        return self.filter(tags=tag_obj)


class QuestionManager(models.Manager.from_queryset(QuestionQuerySet)):
    pass


class Question(models.Model):
    title = models.CharField("Заголовок", max_length=255)
    text = models.TextField("Текст вопроса")
    
    author = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True,  
        related_name='questions', 
        verbose_name="Автор"
    )
    
    tags = models.ManyToManyField(Tag, related_name='questions', verbose_name="Теги")
    rating = models.IntegerField("Рейтинг", default=0)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)

    objects = QuestionManager()

    class Meta:
        # indexes = [
        #     GinIndex(fields=['title', 'text'], name='question_search_gin'),
        # ]
        verbose_name = 'Вопрос'
        verbose_name_plural = 'Вопросы'

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('questions:question', kwargs={'pk': self.pk})


class Answer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers', verbose_name="Вопрос")
    
    author = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name='answers', 
        verbose_name="Автор"
    )
    
    text = models.TextField("Текст ответа")
    rating = models.IntegerField("Рейтинг", default=0)
    is_correct = models.BooleanField("Правильный ответ", default=False)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)

    class Meta:
        verbose_name = 'Ответ'
        verbose_name_plural = 'Ответы'

    def __str__(self):
        return f"Ответ #{self.id} от {self.author.username if self.author else 'Гость'}"


class QuestionLike(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, verbose_name="Вопрос")

    class Meta:
        unique_together = ['user', 'question']
        verbose_name = 'Лайк вопроса'
        verbose_name_plural = 'Лайки вопросов'

    def __str__(self):
        return f"Лайк от {self.user.username}"


class AnswerLike(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    answer = models.ForeignKey(Answer, on_delete=models.CASCADE, verbose_name="Ответ")

    class Meta:
        unique_together = ['user', 'answer']
        verbose_name = 'Лайк ответа'
        verbose_name_plural = 'Лайки ответов'

    def __str__(self):
        return f"Лайк от {self.user.username}"
    
    # questions/management/commands/create_fulltext_index.py
from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = 'Создаёт FULLTEXT индекс для полнотекстового поиска'
    
    def handle(self, *args, **kwargs):
        with connection.cursor() as cursor:
            try:
                cursor.execute("""
                    ALTER TABLE questions_question 
                    ADD FULLTEXT INDEX ft_question_search (title, text)
                """)
                self.stdout.write(self.style.SUCCESS('✅ FULLTEXT index created'))
            except Exception as e:
                if 'Duplicate key name' in str(e):
                    self.stdout.write(self.style.WARNING('⚠️ Index already exists'))
                else:
                    raise