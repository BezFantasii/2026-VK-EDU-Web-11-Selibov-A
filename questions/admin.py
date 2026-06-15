from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import Profile, Question, Answer, Tag, QuestionLike, AnswerLike


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Профиль'


class UserAdminWithProfile(UserAdmin):
    inlines = [ProfileInline]


admin.site.unregister(User)
admin.site.register(User, UserAdminWithProfile)


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 1
    fields = ['author', 'text', 'rating', 'is_correct']
    readonly_fields = ['author']


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'rating', 'created_at']
    search_fields = ['title', 'text']
    list_filter = ['created_at', 'tags']
    inlines = [AnswerInline]
    
    list_select_related = ['author']
    
    raw_id_fields = ['author', 'tags']


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ['question', 'author', 'rating', 'created_at']
    search_fields = ['text']
    list_select_related = ['question', 'author']
    raw_id_fields = ['question', 'author']


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']


@admin.register(QuestionLike)
class QuestionLikeAdmin(admin.ModelAdmin):
    list_display = ['user', 'question']
    list_select_related = ['user', 'question']
    raw_id_fields = ['user', 'question']


@admin.register(AnswerLike)
class AnswerLikeAdmin(admin.ModelAdmin):
    list_display = ['user', 'answer']
    list_select_related = ['user', 'answer']
    raw_id_fields = ['user', 'answer']