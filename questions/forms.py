from django import forms
from .models import Question, Answer, Tag


class AskForm(forms.ModelForm):
    tags_input = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'python, django, sql',
            'class': 'form-control'
        }),
        label='Теги (через запятую)'
    )
    
    class Meta:
        model = Question
        fields = ['title', 'text']
        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'Заголовок вопроса',
                'class': 'form-control'
            }),
            'text': forms.Textarea(attrs={
                'placeholder': 'Опишите ваш вопрос подробно',
                'class': 'form-control',
                'rows': 6
            })
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
    
    def clean_tags_input(self):
        tags_str = self.cleaned_data.get('tags_input', '')
        tag_names = [t.strip().lower() for t in tags_str.split(',') if t.strip()]
        return tag_names
    
    def save(self, commit=True):
        question = super().save(commit=False)
        question.author = self.user
        
        if commit:
            question.save()
            # Создаём/получаем теги и связываем
            tag_names = self.cleaned_data.get('tags_input', [])
            for tag_name in tag_names:
                tag, _ = Tag.objects.get_or_create(name=tag_name)
                question.tags.add(tag)
        
        return question


class AnswerForm(forms.ModelForm):
    class Meta:
        model = Answer
        fields = ['text']
        widgets = {
            'text': forms.Textarea(attrs={
                'placeholder': 'Введите ваш ответ',
                'class': 'form-control',
                'rows': 4
            })
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        self.question = kwargs.pop('question', None)
        super().__init__(*args, **kwargs)
    
    def save(self, commit=True):
        answer = super().save(commit=False)
        answer.author = self.user
        answer.question = self.question
        
        if commit:
            answer.save()
        
        return answer