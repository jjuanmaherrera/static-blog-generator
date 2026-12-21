# Blog Generator

A simple static site generator that transforms Markdown files into a styled HTML blog.

## Features

- **Markdown to HTML**: Converts Markdown content into HTML with Table of Contents support.
- **SEO Optimized**: Automatically generates meta descriptions, canonical tags, `sitemap.xml`, and `robots.txt`.
- **Interactive Question Decks**: Use a custom syntax to create interactive Q&A sections.
- **Automatic Image Handling**: Automatically maps local image paths to the correct web-accessible paths.
- **Templating**: Uses Jinja2 for flexible and clean HTML layouts.

## Getting Started

### Prerequisites

- Python 3.x
- `pip` (Python package installer)

### Installation

1. Clone this repository to your local machine.
2. Install the required dependencies:

   ```bash
   pip install -r requirements.txt
   ```

### Usage

1. **Add Content**: Place your Markdown files in the `content/` directory.
2. **Add Images**: Place any images you want to use in `content/images/`.
3. **Generate Site**: Run the generator script:

   ```bash
   python generator.py
   ```
4. **View Your Blog**: The finished website will be generated in the `public/` directory. 

To view the blog correctly (with working images and links), it is recommended to run a local web server instead of opening the file directly. Navigate to the `public` directory and run:

```bash
cd public
python3 -m http.server 8080
```

Then, open your browser and go to `http://localhost:8080`.

## Configuration

### SEO Configuration

To ensure SEO features like canonical tags and sitemaps work correctly, you **must** set the `BASE_URL` in `generator.py` to your actual domain:

```python
# generator.py
BASE_URL = 'https://yourdomain.com'
```

### Customizing Styles

This project uses Tailwind CSS. To customize the site's appearance:

1. Edit the source CSS file at `templates/assets/css/input.css`.
2. Run `python generator.py` to rebuild the site.

The generator will automatically compile and minify the CSS into `public/assets/css/style.css` during the build process.

## Custom Syntax: Question Decks

You can create interactive "Show Answer" blocks using the following syntax in your Markdown files:

```markdown
::: question
Your interesting question here?

This is the answer or explanation that will be revealed when the user clicks "Show answer".
:::
```

## Markdown Frontmatter

You can add YAML frontmatter to your Markdown files to configure post-specific settings. These settings are crucial for SEO.

| Key | Description |
| --- | --- |
| `title` | The title of the post. |
| `description` | A short description used for the SEO `<meta>` tag. |
| `tags` | A list of tags associated with the post. |
| `draft` | If set to `true`, the post will be skipped during generation. |

Example:

```markdown
---
title: My Post Title
description: A description of my post used for SEO.
tags: [tech, tutorial]
draft: false
---
```

## Project Structure

- `content/`: Source Markdown files and images.
- `templates/`: HTML templates (Jinja2) that define the site's layout.
- `public/`: The output directory containing the generated static website.
- `generator.py`: The main script that performs the transformation and build process.
