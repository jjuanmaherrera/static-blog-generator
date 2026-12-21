import os
import yaml
import markdown
import shutil
import re  # <--- NEW: Required for path transformation
import subprocess
from jinja2 import Environment, FileSystemLoader
from pathlib import Path

# Configuration
CONTENT_DIR = 'content'
TEMPLATE_DIR = 'templates'
OUTPUT_DIR = 'public'
BASE_URL = 'https://jjuanmaherrera.github.io'  # <--- NEW: Replace with your actual domain

env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))

def transform_image_paths(text):
    """
    Finds Markdown images: ![alt](images/photo.png)
    And converts them to: <img src="/assets/img/photo.png" ...>
    """
    # The change: We moved 'images/' OUTSIDE of the capturing parentheses ( )
    # Group 1: (.*?) -> The Alt text
    # Group 2: (.*?) -> The actual filename/path after 'images/'
    pattern = r'!\[(.*?)\]\(images/(.*?)\)'

    # Replacement using only the captured filename (Group 2)
    replacement = r'<img src="/assets/img/\2" alt="\1" class="rounded-lg my-8">'

    return re.sub(pattern, replacement, text)


def transform_question_decks(text):
    """
    Finds Question Decks:
    ::: question
    Question text

    Answer/Explanation/References text
    :::
    And converts them to HTML <details> blocks.
    """
    # Pattern to match the block.
    # Group 1: Question (everything up to first double newline)
    # Group 2: Answer (everything from first double newline to :::)
    pattern = r'::: question\s*\n(.*?)\n\n([\s\S]*?)\n:::'

    def replacement_func(match):
        question = match.group(1).strip()
        answer_md = match.group(2).strip()

        # Convert the answer part from Markdown to HTML
        md_inner = markdown.Markdown(extensions=['extra'])
        answer_html = md_inner.convert(answer_md)

        # Construct the HTML with Tailwind classes
        # We put the question as a paragraph outside the details block
        # to ensure it's always visible.
        html = (
            f'<div class="question-deck my-8">'
            f'<p class="font-semibold text-lg mb-2">{question}</p>'
            f'<details class="group border-l-4 border-gray-200 pl-4 transition-all">'
            f'<summary class="list-none cursor-pointer font-medium text-blue-600 hover:text-blue-800 transition-colors">'
            f'Show answer and explanation <span class="inline-block transition-transform group-open:rotate-180">↓</span>'
            f'</summary>'
            f'<div class="mt-4 prose prose-slate max-w-none">'
            f'{answer_html}'
            f'</div>'
            f'</details>'
            f'</div>'
        )
        return html

    return re.sub(pattern, replacement_func, text, flags=re.DOTALL)


def generate_sitemap(posts, base_url):
    """
    Generates a simple sitemap.xml file.
    """
    sitemap_content = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        f'  <url><loc>{base_url}/index.html</loc></url>',
        f'  <url><loc>{base_url}/about.html</loc></url>',
    ]

    for post in posts:
        # Assuming post['url'] is relative like 'posts/slug.html'
        # We need to ensure it's a proper absolute URL
        url = post['url'].lstrip('/')
        sitemap_content.append(f'  <url><loc>{base_url}/{url}</loc></url>')

    sitemap_content.append('</urlset>')

    output_path = os.path.join(OUTPUT_DIR, 'sitemap.xml')
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(sitemap_content))
    print(f"Generated: {output_path}")

def generate_robots(base_url):
    """
    Generates a basic robots.txt file.
    """
    robots_content = [
        'User-agent: *',
        'Allow: /',
        f'Sitemap: {base_url}/sitemap.xml'
    ]

    output_path = os.path.join(OUTPUT_DIR, 'robots.txt')
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(robots_content))
    print(f"Generated: {output_path}")

def build_site():
    # 1. Prepare Output Directory
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
    os.makedirs(os.path.join(OUTPUT_DIR, 'posts'), exist_ok=True)
    os.makedirs(os.path.join(OUTPUT_DIR, 'assets', 'img'), exist_ok=True)
    os.makedirs(os.path.join(OUTPUT_DIR, 'assets', 'css'), exist_ok=True)

    # Build Tailwind CSS
    print("Building Tailwind CSS...")
    subprocess.run([
        "/usr/local/bin/tailwindcss",
        "-i", "templates/assets/css/input.css",
        "-o", os.path.join(OUTPUT_DIR, "assets/css/style.css"),
        "--minify"
    ], check=True)

    # 2. NEW: Copy local images from content/images to public/assets/img
    src_images = os.path.join(CONTENT_DIR, 'images')
    dest_images = os.path.join(OUTPUT_DIR, 'assets', 'img')

    if os.path.exists(src_images):
        for file in os.listdir(src_images):
            shutil.copy2(os.path.join(src_images, file), os.path.join(dest_images, file))
        print(f"Copied images to {dest_images}")

    posts_metadata = []

    # 3. Process Markdown Files
    for md_file in Path(CONTENT_DIR).glob('*.md'):
        with open(md_file, 'r', encoding='utf-8') as f:
            raw_content = f.read()

        if raw_content.startswith('---'):
            parts = raw_content.split('---', 2)
            metadata = yaml.safe_load(parts[1])
            md_text = parts[2]
        else:
            metadata = {'title': md_file.stem, 'description': ''}
            md_text = raw_content

        # Skip if it's a draft
        if metadata.get('draft') is True:
            print(f"Skipping draft: {md_file.name}")
            continue


        # --- NEW STEP: Transform the image paths BEFORE converting to HTML ---
        md_text = transform_image_paths(md_text)
        # --- NEW STEP: Transform Question Decks ---
        md_text = transform_question_decks(md_text)

        md = markdown.Markdown(extensions=['toc', 'extra'])
        html_content = md.convert(md_text)
        toc_html = md.toc

        slug = md_file.stem
        post_url = f"posts/{slug}.html"

        post_data = {
            'title': metadata.get('title', md_file.stem),
            'description': metadata.get('description', '') or md_text[:150].strip().replace('\n', ' ') + '...',
            'slug': slug,
            'url': post_url,
            'tags': metadata.get('tags', [])
        }
        posts_metadata.append(post_data)

        # 4. Render Post Page
        template = env.get_template('post.html')
        output = template.render(
            title=post_data['title'],
            description=post_data['description'],
            canonical_url=f"{BASE_URL}/{post_url.lstrip('/')}",
            content=html_content,
            toc=toc_html,
            nav_prefix="../",
            tags=post_data['tags']
        )

        with open(os.path.join(OUTPUT_DIR, 'posts', f'{slug}.html'), 'w', encoding='utf-8') as f:
            f.write(output)
        print(f"Generated: {post_url}")

    # 5. Render Home Page
    index_template = env.get_template('index.html')
    index_output = index_template.render(
        posts=posts_metadata,
        title="Home",
        description="Welcome to my blog. Explore my latest posts on technology and more.",
        canonical_url=f"{BASE_URL}/index.html",
        nav_prefix=""
    )
    with open(os.path.join(OUTPUT_DIR, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(index_output)
    print("Generated: index.html")

    # 6. Render About Page
    try:
        about_template = env.get_template('about.html')
        about_output = about_template.render(
            title="About",
            description="Learn more about the author and the purpose of this blog.",
            canonical_url=f"{BASE_URL}/about.html",
            nav_prefix=""
        )
        with open(os.path.join(OUTPUT_DIR, 'about.html'), 'w', encoding='utf-8') as f:
            f.write(about_output)
        print("Generated: about.html")
    except:
        pass

    # 7. SEO Assets
    generate_sitemap(posts_metadata, BASE_URL)
    generate_robots(BASE_URL)

if __name__ == "__main__":
    build_site()
