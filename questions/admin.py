from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import Profile, Question, Answer, Tag, QuestionLike, AnswerLike


class ProfileInline(admin.StackedInline):
    model = Profile


class UserAdminWithProfile(UserAdmin):
    inlines = [ProfileInline]


admin.site.unregister(User)
admin.site.register(User, UserAdminWithProfile)


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 1


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'rating', 'created_at']
    search_fields = ['title', 'text']
    list_filter = ['created_at', 'tags']
    inlines = [AnswerInline]


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ['question', 'author', 'rating', 'created_at']
    search_fields = ['text']


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ['name']


admin.site.register(QuestionLike)
admin.site.register(AnswerLike)