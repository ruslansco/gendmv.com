from datetime import datetime
from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile
from django.utils.text import slugify
from django.conf import settings
from django.utils import timezone
from django.utils.text import Truncator
import os
import re
import requests
#import pymysql
import random
from urllib.parse import urlparse
from django.utils.html import strip_tags
#from unidecode import unidecode
from gendmv.models import Post, User, Category, Tag, Comment, PostImage
from gendmv.utils import compress_image

class Command(BaseCommand):
    help = 'Import WordPress posts and images into Django'

    def handle(self, *args, **kwargs):
        # Connect to WordPress MySQL database
        wp_db = pymysql.connect(
            host='130.51.21.166',
            user='la-db',
            password='vP4lGfyplhORyxQ5scvY',
            database='la-db'
        )
        self.wp_cursor = wp_db.cursor(pymysql.cursors.DictCursor)

        # Fetch WordPress posts
        self.wp_cursor.execute("SELECT * FROM wp_posts WHERE post_type='post' AND post_status='publish' ORDER BY post_date DESC")
        wp_posts = self.wp_cursor.fetchall()

        for wp_post in wp_posts:
            random_numbers = [random.randint(3000, 6000), random.randint(15001, 100000)]
            distributions = [0.6, 0.4]
            random_number = random.choices(random_numbers, distributions, k=1)[0]

            self.import_post(wp_post, random_number)

        wp_db.close()

    def import_post(self, wp_post, random_number):
        # Fetch or create author
        author = User.objects.get(username='la_kg')

        # Fetch or create categories and tags
        categories = self.get_categories(wp_post['ID'])
        tags = self.get_tags(wp_post['ID'])

        # Download featured image
        featured_image = self.get_featured_image(wp_post['ID'], wp_post['post_date'])

        # Convert naive datetime to timezone-aware datetime
        published_date = wp_post['post_date']
        if isinstance(published_date, datetime):
            # Assuming the datetime from WP is naive
            published_date = timezone.make_aware(published_date, timezone.get_current_timezone())   

        # Create or update post
        post, created = Post.objects.get_or_create(
            slug=slugify(unidecode(str(wp_post['post_title']))),
            defaults={
                'title': wp_post['post_title'],
                'author': author,
                'excerpt': wp_post['post_excerpt'],
                'original_content': wp_post['post_content'],
                'status': 'published',
                'published_date': published_date,
                'featured_image': featured_image,
                'likes': random_number // 2,
                'views': random_number,
                'share_count': random_number // 3,
            }
        )

        # Initialize updated_content with the original post content
        updated_content = wp_post['post_content']
        image_urls = re.findall(r'src="(https://la.kg/[^"]+)"', updated_content)
    
        for image_url in image_urls:     
            new_image_path = self.download_image(image_url, published_date)
            updated_content = updated_content.replace(image_url, f"{new_image_path}")
            # Create a PostImage record for each downloaded image
            post_image = PostImage.objects.create(
                post=post,  # Use the post instance created or updated below
                image_path=new_image_path,
                old_image_url=image_url,
            )
        
        post.content = updated_content
        post.text_content = strip_tags(updated_content).replace('\n', ' ') 
        excerpt = Truncator(strip_tags(updated_content).replace('\n', ' ')).chars(250, truncate=' ...')
        post.excerpt = excerpt
        post.save()
        
        if not created:
            post.title = wp_post['post_title']
            post.excerpt = excerpt
            post.original_content = wp_post['post_content']
            post.content = updated_content
            post.text_content = strip_tags(updated_content).replace('\n', ' ') 
            post.published_date = published_date
            if featured_image:
                post.featured_image = featured_image
            post.save()
        
        
        post.categories.set(categories)
        post.tags.set(tags)

        # Download and save post content images
        #self.download_content_images(post)

        # Import comments
        self.import_comments(post, wp_post['ID'])

    def get_featured_image(self, post_id, post_date):
        # Fetch the thumbnail ID from wp_postmeta
        self.wp_cursor.execute("SELECT meta_value FROM wp_postmeta WHERE post_id = %s AND meta_key = '_thumbnail_id'", (post_id,))
        result = self.wp_cursor.fetchone()
        if not result:
            return None

        thumbnail_id = result['meta_value']

        # Fetch the actual image details from wp_posts
        self.wp_cursor.execute("SELECT * FROM wp_posts WHERE ID = %s", (thumbnail_id,))
        child_post = self.wp_cursor.fetchone()
        if not child_post:
            return None

        # Fetch the attached file path from wp_postmeta
        self.wp_cursor.execute("SELECT meta_value FROM wp_postmeta WHERE post_id = %s AND meta_key = '_wp_attached_file'", (thumbnail_id,))
        file_meta = self.wp_cursor.fetchone()
        if not file_meta:
            return None

        # Construct the full image URL
        image_relative_path = file_meta['meta_value']
        image_url = f"https://la.kg/wp-content/uploads/{image_relative_path}"
        return self.download_image(image_url, post_date)


    def get_categories(self, post_id):
        # Fetch WordPress categories
        categories = []
        self.wp_cursor.execute("SELECT t.* FROM wp_terms t JOIN wp_term_taxonomy tt ON t.term_id = tt.term_id JOIN wp_term_relationships tr ON tt.term_taxonomy_id = tr.term_taxonomy_id WHERE tr.object_id = %s AND tt.taxonomy = 'category'", (post_id,))
        wp_categories = self.wp_cursor.fetchall()
        print(f'wp_categories: {wp_categories}')
        for wp_category in wp_categories:
            category, _ = Category.objects.get_or_create(name=wp_category['name'], slug=slugify(wp_category['slug']))
            categories.append(category)

        return categories

    def get_tags(self, post_id):
        # Fetch WordPress tags
        tags = []
        self.wp_cursor.execute("SELECT t.* FROM wp_terms t JOIN wp_term_taxonomy tt ON t.term_id = tt.term_id JOIN wp_term_relationships tr ON tt.term_taxonomy_id = tr.term_taxonomy_id WHERE tr.object_id = %s AND tt.taxonomy = 'post_tag'", (post_id,))
        wp_tags = self.wp_cursor.fetchall()
        print(f'wp_tags: {wp_tags}')
        for wp_tag in wp_tags:
            tag, _ = Tag.objects.get_or_create(name=wp_tag['name'], slug=slugify(wp_tag['slug']))
            tags.append(tag)

        return tags

    def download_image(self, image_url, post_date):
        if not image_url:
            return None

        # Extract the filename from the image URL
        url_path = urlparse(image_url).path
        filename = os.path.basename(url_path)
        if not filename:
            return None

        # Define the path where the image will be saved
        image_path = os.path.join(settings.MEDIA_ROOT, 'post_images', post_date.strftime('%Y'), post_date.strftime('%m'))
        os.makedirs(image_path, exist_ok=True)
        image_full_path = os.path.join(image_path, filename)

        if os.path.isdir(image_full_path):
            return None

        # Download and save the image
        response = requests.get(image_url, stream=True)
        if response.status_code == 200:
            with open(image_full_path, 'wb') as image_file:
                for chunk in response.iter_content(1024):
                    image_file.write(chunk)
            
            # Compress the image before saving
            compressed_image_path = compress_image(image_full_path)
            return f'post_images/{post_date.strftime("%Y")}/{post_date.strftime("%m")}/{compressed_image_path}'
        return None

    def download_content_images(self, post):
        image_urls = re.findall(r'src="(https://la.kg/[^"]+)"', post.content)
        for image_url in image_urls:
            new_image_path = self.download_image(image_url, post.published_date)
            if new_image_path:
                post.content = post.content.replace(image_url, f"{new_image_path}")
        post.save()

    def import_comments(self, post, wp_post_id):
        # Fetch WordPress comments
        self.wp_cursor.execute("SELECT * FROM wp_comments WHERE comment_post_ID = %s AND comment_approved = '1'", (wp_post_id,))
        wp_comments = self.wp_cursor.fetchall()

        for wp_comment in wp_comments:
            author, _ = User.objects.get_or_create(
            username=slugify(wp_comment['comment_author']),
            defaults={
                'full_name': wp_comment['comment_author'], 
                'email': slugify(wp_comment['comment_author'])+'@la.kg',
            }
            )
            if not _:
                author.full_name=wp_comment['comment_author'], 
                author.email=slugify(wp_comment['comment_author'])+'@la.kg',
                author.save()
            Comment.objects.create(
                post=post,
                author=author,
                content=wp_comment['comment_content'],
                status='approved',
            )