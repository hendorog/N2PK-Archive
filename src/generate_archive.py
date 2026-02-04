#!/usr/bin/env python3
"""
N2PK VNA Message Archive Generator
Converts Yahoo Groups export to static HTML archive
"""

import os
import re
import html
import json
from datetime import datetime
from collections import defaultdict
from pathlib import Path

# Configuration
INPUT_FILE = "messages-8-20-2004-thru-10-22-2019.txt"
OUTPUT_DIR = "archive"
GROUP_NAME = "N2PK-VNA"
GROUP_DESCRIPTION = "N2PK Vector Network Analyzer Discussion Group"

def parse_messages(filename):
    """Parse the pipe-delimited message file."""
    messages = []
    with open(filename, 'r', encoding='utf-8', errors='replace') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split('|')
            if len(parts) >= 6:
                msg = {
                    'id': parts[0],
                    'topic_id': parts[1],
                    'timestamp': parts[2],
                    'author': parts[3],
                    'subject': parts[4],
                    'body': '|'.join(parts[5:]).rstrip('|')  # Body may contain pipes
                }
                try:
                    msg['datetime'] = datetime.strptime(msg['timestamp'], '%Y-%m-%d %H:%M:%S')
                except:
                    continue
                messages.append(msg)
    return messages

def clean_body(body):
    """Clean up message body, stripping Yahoo HTML cruft."""
    # Convert double-space line breaks to newlines (original format)
    body = body.replace('  ', '\n')

    # Remove Yahoo Groups CSS/HTML styling
    body = re.sub(r'<!--.*?-->', '', body, flags=re.DOTALL)
    body = re.sub(r'<style[^>]*>.*?</style>', '', body, flags=re.DOTALL | re.IGNORECASE)
    body = re.sub(r'#ygrps-yiv-\d+[^}]+\}', '', body)

    # Convert some HTML to readable text
    body = re.sub(r'<br\s*/?>', '\n', body, flags=re.IGNORECASE)
    body = re.sub(r'<p[^>]*>', '\n\n', body, flags=re.IGNORECASE)
    body = re.sub(r'</p>', '', body, flags=re.IGNORECASE)
    body = re.sub(r'<b>([^<]*)</b>', r'\1', body, flags=re.IGNORECASE)
    body = re.sub(r'<i>([^<]*)</i>', r'\1', body, flags=re.IGNORECASE)

    # Preserve links
    body = re.sub(r'<a[^>]*href=["\']([^"\']+)["\'][^>]*>([^<]*)</a>', r'\2 (\1)', body, flags=re.IGNORECASE)

    # Remove remaining HTML tags
    body = re.sub(r'<[^>]+>', '', body)

    # Clean up whitespace
    body = re.sub(r'\n{3,}', '\n\n', body)
    body = body.strip()

    return body

def linkify(text):
    """Convert URLs to clickable links."""
    url_pattern = r'(https?://[^\s<>"{}|\\^`\[\]]+)'
    return re.sub(url_pattern, r'<a href="\1" target="_blank" rel="noopener">\1</a>', text)

def format_body_html(body):
    """Format message body as HTML."""
    body = clean_body(body)
    body = html.escape(body)
    body = linkify(body)

    # Format quoted text
    lines = body.split('\n')
    formatted_lines = []
    in_quote = False
    for line in lines:
        if line.strip().startswith('&gt;') or line.strip().startswith('>'):
            if not in_quote:
                formatted_lines.append('<div class="quote">')
                in_quote = True
            formatted_lines.append(line)
        else:
            if in_quote:
                formatted_lines.append('</div>')
                in_quote = False
            formatted_lines.append(line)
    if in_quote:
        formatted_lines.append('</div>')

    body = '\n'.join(formatted_lines)
    body = body.replace('\n', '<br>\n')
    return body

def get_css():
    """Return the CSS stylesheet."""
    return '''
:root {
    --primary-color: #1a73e8;
    --primary-dark: #1557b0;
    --bg-color: #f8f9fa;
    --card-bg: #ffffff;
    --text-color: #202124;
    --text-secondary: #5f6368;
    --border-color: #dadce0;
    --hover-bg: #f1f3f4;
}

* {
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
    background-color: var(--bg-color);
    color: var(--text-color);
    margin: 0;
    padding: 0;
    line-height: 1.6;
}

.container {
    max-width: 1200px;
    margin: 0 auto;
    padding: 0 20px;
}

header {
    background: var(--primary-color);
    color: white;
    padding: 20px 0;
    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

header h1 {
    margin: 0;
    font-size: 24px;
    font-weight: 500;
}

header h1 a {
    color: white;
    text-decoration: none;
}

header p {
    margin: 5px 0 0;
    opacity: 0.9;
    font-size: 14px;
}

nav.breadcrumb {
    background: var(--card-bg);
    padding: 12px 0;
    border-bottom: 1px solid var(--border-color);
    font-size: 14px;
}

nav.breadcrumb a {
    color: var(--primary-color);
    text-decoration: none;
}

nav.breadcrumb a:hover {
    text-decoration: underline;
}

nav.breadcrumb span {
    color: var(--text-secondary);
    margin: 0 8px;
}

main {
    padding: 20px 0;
}

.card {
    background: var(--card-bg);
    border-radius: 8px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    margin-bottom: 20px;
    overflow: hidden;
}

.card-header {
    padding: 16px 20px;
    border-bottom: 1px solid var(--border-color);
    background: var(--bg-color);
}

.card-header h2 {
    margin: 0;
    font-size: 18px;
    font-weight: 500;
}

.card-body {
    padding: 20px;
}

/* Archive navigation */
.archive-nav {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
    gap: 16px;
}

.year-section {
    margin-bottom: 24px;
}

.year-section h3 {
    font-size: 16px;
    color: var(--text-secondary);
    margin: 0 0 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border-color);
}

.month-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
}

.month-link {
    display: block;
    padding: 8px 12px;
    background: var(--bg-color);
    border-radius: 4px;
    text-decoration: none;
    color: var(--text-color);
    font-size: 14px;
    transition: background-color 0.2s;
}

.month-link:hover {
    background: var(--primary-color);
    color: white;
}

.month-link .count {
    color: var(--text-secondary);
    font-size: 12px;
}

.month-link:hover .count {
    color: rgba(255,255,255,0.8);
}

/* Message list */
.message-list {
    list-style: none;
    padding: 0;
    margin: 0;
}

.message-item {
    padding: 16px 20px;
    border-bottom: 1px solid var(--border-color);
    transition: background-color 0.2s;
}

.message-item:last-child {
    border-bottom: none;
}

.message-item:hover {
    background: var(--hover-bg);
}

.message-item a {
    text-decoration: none;
}

.message-subject {
    font-weight: 500;
    color: var(--text-color);
    margin-bottom: 4px;
}

.message-subject:hover {
    color: var(--primary-color);
}

.message-meta {
    font-size: 13px;
    color: var(--text-secondary);
}

.message-meta .author {
    font-weight: 500;
    color: var(--text-color);
}

/* Single message view */
.message-header {
    padding: 20px;
    border-bottom: 1px solid var(--border-color);
}

.message-header h2 {
    margin: 0 0 12px;
    font-size: 20px;
    font-weight: 500;
}

.message-info {
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
    font-size: 14px;
    color: var(--text-secondary);
}

.message-info strong {
    color: var(--text-color);
}

.message-body {
    padding: 20px;
    font-family: 'SF Mono', Monaco, 'Cascadia Code', monospace;
    font-size: 14px;
    white-space: pre-wrap;
    word-wrap: break-word;
    line-height: 1.7;
}

.message-body .quote {
    border-left: 3px solid var(--border-color);
    padding-left: 12px;
    margin: 8px 0;
    color: var(--text-secondary);
}

.message-body a {
    color: var(--primary-color);
    word-break: break-all;
}

/* Thread navigation */
.thread-nav {
    padding: 16px 20px;
    background: var(--bg-color);
    border-top: 1px solid var(--border-color);
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 12px;
}

.thread-nav a {
    color: var(--primary-color);
    text-decoration: none;
    font-size: 14px;
}

.thread-nav a:hover {
    text-decoration: underline;
}

/* Search */
.search-box {
    margin-bottom: 20px;
}

.search-box input {
    width: 100%;
    padding: 12px 16px;
    font-size: 16px;
    border: 1px solid var(--border-color);
    border-radius: 8px;
    outline: none;
    transition: border-color 0.2s, box-shadow 0.2s;
}

.search-box input:focus {
    border-color: var(--primary-color);
    box-shadow: 0 0 0 3px rgba(26, 115, 232, 0.1);
}

.search-results {
    display: none;
}

.search-results.active {
    display: block;
}

/* Stats */
.stats {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 16px;
    margin-bottom: 24px;
}

.stat-card {
    background: var(--card-bg);
    padding: 20px;
    border-radius: 8px;
    text-align: center;
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
}

.stat-card .number {
    font-size: 32px;
    font-weight: 600;
    color: var(--primary-color);
}

.stat-card .label {
    font-size: 14px;
    color: var(--text-secondary);
    margin-top: 4px;
}

/* Responsive */
@media (max-width: 768px) {
    .month-grid {
        grid-template-columns: repeat(3, 1fr);
    }

    .message-info {
        flex-direction: column;
        gap: 8px;
    }

    .thread-nav {
        flex-direction: column;
    }
}

@media (max-width: 480px) {
    .month-grid {
        grid-template-columns: repeat(2, 1fr);
    }
}

footer {
    text-align: center;
    padding: 20px;
    color: var(--text-secondary);
    font-size: 14px;
    border-top: 1px solid var(--border-color);
    margin-top: 40px;
}
'''

def get_search_js(search_index_json):
    """Return the JavaScript for client-side search with embedded index."""
    return '''const searchIndex = ''' + search_index_json + ''';
let searchTimeout = null;

function search(query) {
    if (!query || query.length < 2) return [];
    const terms = query.toLowerCase().split(/\\s+/);
    const results = [];
    for (const msg of searchIndex) {
        const searchText = (msg.s + ' ' + msg.a + ' ' + msg.b).toLowerCase();
        const matches = terms.every(term => searchText.includes(term));
        if (matches) {
            results.push(msg);
            if (results.length >= 50) break;
        }
    }
    return results;
}

function getBasePath() {
    const path = window.location.pathname;
    if (path.includes('/messages/')) return '../';
    if (path.match(/\\/\\d{4}\\/\\d{2}/)) return '../../';
    if (path.match(/\\/\\d{4}\\//)) return '../';
    return '';
}

function renderSearchResults(results) {
    const container = document.getElementById('search-results');
    const basePath = getBasePath();
    if (results.length === 0) {
        container.innerHTML = '<div class="card-body">No messages found.</div>';
        return;
    }
    let html = '<ul class="message-list">';
    for (const msg of results) {
        const date = new Date(msg.d);
        const dateStr = date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
        html += '<li class="message-item"><a href="' + basePath + 'messages/' + msg.i + '.html">' +
            '<div class="message-subject">' + escapeHtml(msg.s) + '</div>' +
            '<div class="message-meta"><span class="author">' + escapeHtml(msg.a) + '</span> - ' + dateStr + '</div>' +
            '</a></li>';
    }
    html += '</ul>';
    container.innerHTML = html;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function handleSearch(event) {
    const query = event.target.value.trim();
    const resultsDiv = document.getElementById('search-results');
    const mainContent = document.getElementById('main-content');
    clearTimeout(searchTimeout);
    if (query.length < 2) {
        resultsDiv.classList.remove('active');
        if (mainContent) mainContent.style.display = '';
        return;
    }
    searchTimeout = setTimeout(function() {
        const results = search(query);
        renderSearchResults(results);
        resultsDiv.classList.add('active');
        if (mainContent) mainContent.style.display = 'none';
    }, 200);
}

document.addEventListener('DOMContentLoaded', function() {
    const searchInput = document.getElementById('search-input');
    if (searchInput) {
        searchInput.addEventListener('input', handleSearch);
    }
});
'''

def generate_html_header(title, breadcrumbs=None, extra_path=''):
    """Generate HTML header with navigation."""
    bc_html = ''
    if breadcrumbs:
        bc_parts = [f'<a href="{extra_path}index.html">Archive</a>']
        for text, link in breadcrumbs:
            if link:
                bc_parts.append(f'<a href="{extra_path}{link}">{text}</a>')
            else:
                bc_parts.append(text)
        bc_html = f'''
    <nav class="breadcrumb">
        <div class="container">
            {' <span>/</span> '.join(bc_parts)}
        </div>
    </nav>'''

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(title)} - {GROUP_NAME} Archive</title>
    <link rel="stylesheet" href="{extra_path}style.css">
</head>
<body>
    <header>
        <div class="container">
            <h1><a href="{extra_path}index.html">{GROUP_NAME}</a></h1>
            <p>{GROUP_DESCRIPTION}</p>
        </div>
    </header>{bc_html}
    <main>
        <div class="container">
'''

def generate_html_footer(extra_path=''):
    """Generate HTML footer."""
    return f'''
        </div>
    </main>
    <footer>
        <div class="container">
            {GROUP_NAME} Message Archive | Generated from Yahoo Groups export
        </div>
    </footer>
    <script src="{extra_path}search.js"></script>
</body>
</html>'''

def generate_message_page(msg, prev_msg, next_msg, thread_msgs, output_dir):
    """Generate individual message page."""
    msg_dir = output_dir / 'messages'
    msg_dir.mkdir(exist_ok=True)

    date_str = msg['datetime'].strftime('%B %d, %Y at %H:%M')

    # Thread navigation
    thread_html = ''
    if len(thread_msgs) > 1:
        thread_html = '<div class="card-header"><h3>Thread</h3></div><ul class="message-list">'
        for tm in thread_msgs:
            active = ' style="background: var(--hover-bg);"' if tm['id'] == msg['id'] else ''
            thread_html += f'''
            <li class="message-item"{active}>
                <a href="{tm['id']}.html">
                    <div class="message-subject">{html.escape(tm['subject'])}</div>
                    <div class="message-meta">
                        <span class="author">{html.escape(tm['author'])}</span> - {tm['datetime'].strftime('%b %d, %Y')}
                    </div>
                </a>
            </li>'''
        thread_html += '</ul>'

    # Navigation
    nav_html = '<div class="thread-nav">'
    if prev_msg:
        nav_html += f'<a href="{prev_msg["id"]}.html">&larr; Previous: {html.escape(prev_msg["subject"][:50])}</a>'
    else:
        nav_html += '<span></span>'
    if next_msg:
        nav_html += f'<a href="{next_msg["id"]}.html">Next: {html.escape(next_msg["subject"][:50])} &rarr;</a>'
    nav_html += '</div>'

    year = msg['datetime'].year
    month = msg['datetime'].month

    content = generate_html_header(
        msg['subject'],
        [(str(year), f'{year}/index.html'),
         (msg['datetime'].strftime('%B'), f'{year}/{month:02d}/index.html'),
         (f'Message #{msg["id"]}', None)],
        '../'
    )

    content += f'''
            <div class="search-box">
                <input type="text" id="search-input" placeholder="Search messages...">
            </div>
            <div id="search-results" class="search-results card"></div>

            <div id="main-content">
                <div class="card">
                    <div class="message-header">
                        <h2>{html.escape(msg['subject'])}</h2>
                        <div class="message-info">
                            <div><strong>From:</strong> {html.escape(msg['author'])}</div>
                            <div><strong>Date:</strong> {date_str}</div>
                            <div><strong>Message:</strong> #{msg['id']}</div>
                        </div>
                    </div>
                    <div class="message-body">{format_body_html(msg['body'])}</div>
                    {nav_html}
                </div>

                {f'<div class="card">{thread_html}</div>' if thread_html else ''}
            </div>
'''

    content += generate_html_footer('../')

    with open(msg_dir / f'{msg["id"]}.html', 'w', encoding='utf-8') as f:
        f.write(content)

def generate_month_page(year, month, messages, output_dir):
    """Generate monthly archive page."""
    month_dir = output_dir / str(year) / f'{month:02d}'
    month_dir.mkdir(parents=True, exist_ok=True)

    month_name = datetime(year, month, 1).strftime('%B %Y')

    content = generate_html_header(
        month_name,
        [(str(year), f'{year}/index.html'), (datetime(year, month, 1).strftime('%B'), None)],
        '../../'
    )

    content += f'''
            <div class="search-box">
                <input type="text" id="search-input" placeholder="Search messages...">
            </div>
            <div id="search-results" class="search-results card"></div>

            <div id="main-content">
                <div class="card">
                    <div class="card-header">
                        <h2>{month_name} ({len(messages)} messages)</h2>
                    </div>
                    <ul class="message-list">
'''

    for msg in messages:
        date_str = msg['datetime'].strftime('%b %d')
        content += f'''
                        <li class="message-item">
                            <a href="../../messages/{msg['id']}.html">
                                <div class="message-subject">{html.escape(msg['subject'])}</div>
                                <div class="message-meta">
                                    <span class="author">{html.escape(msg['author'])}</span> - {date_str}
                                </div>
                            </a>
                        </li>
'''

    content += '''
                    </ul>
                </div>
            </div>
'''
    content += generate_html_footer('../../')

    with open(month_dir / 'index.html', 'w', encoding='utf-8') as f:
        f.write(content)

def generate_year_page(year, months_data, output_dir):
    """Generate yearly index page."""
    year_dir = output_dir / str(year)
    year_dir.mkdir(exist_ok=True)

    total_messages = sum(len(msgs) for msgs in months_data.values())

    content = generate_html_header(str(year), [(str(year), None)], '../')

    content += f'''
            <div class="search-box">
                <input type="text" id="search-input" placeholder="Search messages...">
            </div>
            <div id="search-results" class="search-results card"></div>

            <div id="main-content">
                <div class="card">
                    <div class="card-header">
                        <h2>{year} Archive ({total_messages} messages)</h2>
                    </div>
                    <div class="card-body">
                        <div class="month-grid">
'''

    for month in range(1, 13):
        if month in months_data:
            count = len(months_data[month])
            month_name = datetime(year, month, 1).strftime('%b')
            content += f'''
                            <a href="{month:02d}/index.html" class="month-link">
                                {month_name} <span class="count">({count})</span>
                            </a>
'''

    content += '''
                        </div>
                    </div>
                </div>
            </div>
'''
    content += generate_html_footer('../')

    with open(year_dir / 'index.html', 'w', encoding='utf-8') as f:
        f.write(content)

def generate_index_page(messages, years_data, output_dir):
    """Generate main index page."""
    # Calculate stats
    total_messages = len(messages)
    unique_authors = len(set(m['author'] for m in messages))
    unique_topics = len(set(m['topic_id'] for m in messages))
    date_range = f"{messages[0]['datetime'].strftime('%b %Y')} - {messages[-1]['datetime'].strftime('%b %Y')}"

    content = generate_html_header('Archive')

    content += f'''
            <div class="search-box">
                <input type="text" id="search-input" placeholder="Search messages...">
            </div>
            <div id="search-results" class="search-results card"></div>

            <div id="main-content">
                <div class="stats">
                    <div class="stat-card">
                        <div class="number">{total_messages:,}</div>
                        <div class="label">Messages</div>
                    </div>
                    <div class="stat-card">
                        <div class="number">{unique_topics:,}</div>
                        <div class="label">Topics</div>
                    </div>
                    <div class="stat-card">
                        <div class="number">{unique_authors:,}</div>
                        <div class="label">Contributors</div>
                    </div>
                    <div class="stat-card">
                        <div class="number">{len(years_data)}</div>
                        <div class="label">Years</div>
                    </div>
                </div>

                <div class="card">
                    <div class="card-header">
                        <h2>Browse by Date</h2>
                    </div>
                    <div class="card-body">
'''

    for year in sorted(years_data.keys(), reverse=True):
        months_data = years_data[year]
        total_year = sum(len(msgs) for msgs in months_data.values())
        content += f'''
                        <div class="year-section">
                            <h3><a href="{year}/index.html">{year}</a> ({total_year} messages)</h3>
                            <div class="month-grid">
'''
        for month in range(1, 13):
            if month in months_data:
                count = len(months_data[month])
                month_name = datetime(year, month, 1).strftime('%b')
                content += f'''
                                <a href="{year}/{month:02d}/index.html" class="month-link">
                                    {month_name} <span class="count">({count})</span>
                                </a>
'''
        content += '''
                            </div>
                        </div>
'''

    content += '''
                    </div>
                </div>
            </div>
'''
    content += generate_html_footer()

    with open(output_dir / 'index.html', 'w', encoding='utf-8') as f:
        f.write(content)

def generate_search_index(messages):
    """Generate search index data."""
    index = []
    for msg in messages:
        # Truncate body for search (first 500 chars)
        body_preview = clean_body(msg['body'])[:500]
        index.append({
            'i': msg['id'],
            's': msg['subject'],
            'a': msg['author'],
            'd': msg['timestamp'],
            'b': body_preview
        })
    return index

def main():
    print(f"Parsing messages from {INPUT_FILE}...")
    messages = parse_messages(INPUT_FILE)
    print(f"Found {len(messages)} messages")

    # Sort by date
    messages.sort(key=lambda m: m['datetime'])

    # Organize by year/month
    years_data = defaultdict(lambda: defaultdict(list))
    for msg in messages:
        years_data[msg['datetime'].year][msg['datetime'].month].append(msg)

    # Build topic index for threading
    topics = defaultdict(list)
    for msg in messages:
        topics[msg['topic_id']].append(msg)

    # Create output directory
    output_dir = Path(OUTPUT_DIR)
    output_dir.mkdir(exist_ok=True)
    (output_dir / 'messages').mkdir(exist_ok=True)

    # Write CSS
    print("Writing stylesheet...")
    with open(output_dir / 'style.css', 'w', encoding='utf-8') as f:
        f.write(get_css())

    # Generate search index and embed in JS
    print("Generating search index...")
    search_index = generate_search_index(messages)
    search_index_json = json.dumps(search_index, ensure_ascii=False)

    print("Writing search script with embedded index...")
    with open(output_dir / 'search.js', 'w', encoding='utf-8') as f:
        f.write(get_search_js(search_index_json))

    # Generate message pages
    print("Generating message pages...")
    for i, msg in enumerate(messages):
        prev_msg = messages[i-1] if i > 0 else None
        next_msg = messages[i+1] if i < len(messages)-1 else None
        thread_msgs = topics[msg['topic_id']]
        generate_message_page(msg, prev_msg, next_msg, thread_msgs, output_dir)
        if (i + 1) % 500 == 0:
            print(f"  Generated {i + 1}/{len(messages)} messages...")

    # Generate month pages
    print("Generating month pages...")
    for year, months_data in years_data.items():
        for month, month_messages in months_data.items():
            generate_month_page(year, month, month_messages, output_dir)

    # Generate year pages
    print("Generating year pages...")
    for year, months_data in years_data.items():
        generate_year_page(year, dict(months_data), output_dir)

    # Generate main index
    print("Generating main index...")
    generate_index_page(messages, dict(years_data), output_dir)

    print(f"\nArchive generated in '{OUTPUT_DIR}/' directory")
    print(f"Open '{OUTPUT_DIR}/index.html' in a browser to view")

if __name__ == '__main__':
    main()
