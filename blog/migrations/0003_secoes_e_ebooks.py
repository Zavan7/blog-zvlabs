from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('blog', '0002_post_publicado_tem_data'),
    ]

    operations = [
        migrations.CreateModel(
            name='Ebook',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('titulo', models.CharField(max_length=200, unique=True, verbose_name='título')),
                ('descricao', models.CharField(help_text='O que a pessoa aprende com o guia.', max_length=300, verbose_name='descrição')),
                ('situacao', models.CharField(choices=[('em_producao', 'Em produção'), ('pronto', 'Pronto')], default='em_producao', max_length=15, verbose_name='situação')),
                ('link', models.URLField(blank=True, help_text='Onde encontrar o e-book. Vazio esconde o link.')),
                ('ordem', models.PositiveSmallIntegerField(default=0, help_text='Menor aparece primeiro.')),
            ],
            options={
                'verbose_name': 'e-book',
                'verbose_name_plural': 'e-books',
                'ordering': ['ordem', 'titulo'],
            },
        ),
        # Os posts que já existem são sobre o Maestro e vão para ZV Labs.
        # Nos novos, a seção é sempre escolhida no admin.
        migrations.AddField(
            model_name='post',
            name='secao',
            field=models.CharField(choices=[('noticias', 'Notícias'), ('rpa', 'RPA'), ('zvlabs', 'ZV Labs')], default='zvlabs', help_text='Página em que o post aparece.', max_length=10, verbose_name='seção'),
            preserve_default=False,
        ),
    ]
