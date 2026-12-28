#!/usr/bin/env bash
# رفع الملفات الصوتية إلى إصدار GitHub الذي يقرأ منه التطبيق.
#
#   bash tools/upload-audio.sh        (يتطلّب مرة واحدة: gh auth login)
#
# آمن للتكرار: يتخطّى ما رُفع بالحجم نفسه، ويستبدل ما اختلف حجمه.
set -u
REPO="taha-majdlawi/ayat-ahkam-app"
TAG="audio-v1"
cd "$(dirname "$0")/.." || exit 1

command -v gh >/dev/null 2>&1 || PATH="$PATH:/c/Program Files/GitHub CLI"
command -v gh >/dev/null 2>&1 || { echo "ثبّت gh:  winget install --id GitHub.cli -e"; exit 1; }
gh auth status >/dev/null 2>&1 || { echo "شغّل أولاً:  gh auth login"; exit 1; }

ls audio/ep*.m4a >/dev/null 2>&1 || { echo "لا توجد ملفات صوتية في audio/"; exit 1; }
gh release view "$TAG" --repo "$REPO" >/dev/null 2>&1 ||
  gh release create "$TAG" --repo "$REPO" --title "ملفات الصوت" \
    --notes "صوت سلسلة تفسير آيات الأحكام، يقرأ منه التطبيق مباشرة." || exit 1

remote=$(gh release view "$TAG" --repo "$REPO" --json assets -q '.assets[]|"\(.name) \(.size)"')
pending=()
for f in audio/ep*.m4a; do
  size=$(wc -c < "$f" | tr -d ' ')
  grep -qx "$(basename "$f") $size" <<<"$remote" || pending+=("$f")
done
echo "للرفع: ${#pending[@]} ملف"
if [ ${#pending[@]} -gt 0 ]; then
  # gh يرفع عدّة ملفات معاً
  gh release upload "$TAG" "${pending[@]}" --repo "$REPO" --clobber || {
    echo "تعذّر رفع بعض الملفات. أعد تشغيل السكربت ليُكمل."; exit 1; }
fi
bash tools/verify-audio.sh
