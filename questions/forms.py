from django import forms
from django.core.exceptions import ValidationError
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
        raw = self.cleaned_data.get('tags_input', '')
        tags = [t.strip().lower() for t in raw.split(',') if t.strip()]

        tags = list(dict.fromkeys(tags))
        
        if len(tags) > 5:
            raise ValidationError('Максимум 5 тегов на один вопрос.')
        if any(not t.replace('_', '').isalnum() for t in tags):
            raise ValidationError('Теги могут содержать только буквы, цифры и символ "_".')
            
        return tags
    
    def save(self, commit=True):
        question = super().save(commit=False)
        question.author = self.user
        

        if commit:
            question.save()
            self._attach_tags(question)
        else:
            self._pending_tags = self.cleaned_data.get('tags_input', [])
            
        return question

    def _attach_tags(self, question):
        tag_names = getattr(self, '_pending_tags', self.cleaned_data.get('tags_input', []))
        if not tag_names:
            return
        existing_tags = Tag.objects.filter(name__in=tag_names)
        existing_names = set(existing_tags.values_list('name', flat=True))
        new_tags = [Tag(name=name) for name in tag_names if name not in existing_names]
        if new_tags:
            Tag.objects.bulk_create(new_tags)
        all_tags = list(existing_tags) + new_tags
        question.tags.add(*all_tags)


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