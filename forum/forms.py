from django import forms

from .models import Comment, Community, Post


class CommunityForm(forms.ModelForm):
    class Meta:
        model = Community
        fields = ['display_name', 'description']
        widgets = {
            'display_name': forms.TextInput(attrs={
                'placeholder': 'e.g. Houseplants',
                'class': 'input',
            }),
            'description': forms.Textarea(attrs={
                'placeholder': "What's this community about?",
                'class': 'input',
                'rows': 3,
            }),
        }


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['title', 'body', 'link', 'image']
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'Title', 'class': 'input'}),
            'body': forms.Textarea(attrs={'placeholder': 'Text (optional)', 'class': 'input', 'rows': 5}),
            'link': forms.URLInput(attrs={'placeholder': 'https:// (optional)', 'class': 'input'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        body = cleaned_data.get('body')
        link = cleaned_data.get('link')
        image = cleaned_data.get('image')
        if not body and not link and not image:
            raise forms.ValidationError(
                "Add some text, a link, or an image so people have something to look at."
            )
        return cleaned_data


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['body']
        widgets = {
            'body': forms.Textarea(attrs={
                'placeholder': 'What are your thoughts?',
                'class': 'input',
                'rows': 3,
            }),
        }
