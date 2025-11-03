import os

# مسیر پروژه (پوشه‌ی اصلی)
base_dir = os.path.dirname(os.path.abspath(__file__))

# پسوند فایل‌هایی که باید بررسی بشن
extensions = ('.html', '.py', '.css')

# عبارت‌هایی که باید اصلاح بشن
old_words = ['آموزشیار', 'آموزشیار', 'آموزشیار']  # شامل نیم‌فاصله و فاصله معمولی
new_word = 'آموزشیار'

count = 0
for root, dirs, files in os.walk(base_dir):
    for file in files:
        if file.endswith(extensions):
            file_path = os.path.join(root, file)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                original_content = content
                for old in old_words:
                    content = content.replace(old, new_word)
                if content != original_content:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(content)
                    count += 1
                    print(f'✅ اصلاح شد: {file_path}')
            except Exception as e:
                print(f'⚠️ خطا در {file_path}: {e}')

print(f'\n🎉 عملیات با موفقیت انجام شد! {count} فایل اصلاح شدند.')
