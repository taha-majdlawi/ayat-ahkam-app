import 'package:ayat_ahkam/models/ayah.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('أسماء السور كاملة وبلا تكرار', () {
    expect(surahNames.length, 114);
    expect(surahNames.toSet().length, 114);
    expect(surahNames[1], 'البقرة');
    expect(surahNames[113], 'الناس');
  });

  test('يستخرج الآية وسورتها ورقمها', () {
    final quotes = AyahQuote.extract(
      'قال تعالى: ﴿وَأَقِيمُوا الصَّلَاةَ﴾ [البقرة: 43]، ثم شرحها.',
    );
    expect(quotes.single.surah, 2);
    expect(quotes.single.ayah, 43);
    expect(quotes.single.lastAyah, 43);
    expect(quotes.single.text, 'وَأَقِيمُوا الصَّلَاةَ');
  });

  test('المدى يُنسب إلى أول آية فيه', () {
    final quotes = AyahQuote.extract('﴿قُلْ هُوَ اللَّهُ أَحَدٌ﴾ [الإخلاص: 1-4]');
    expect(quotes.single.surah, 112);
    expect(quotes.single.ayah, 1);
    expect(quotes.single.lastAyah, 4);
  });

  test('أكثر من آية في فقرة واحدة', () {
    final quotes =
        AyahQuote.extract('﴿أ﴾ [النساء: 43] و﴿ب﴾ [المائدة: 6].');
    expect(quotes.map((q) => (q.surah, q.ayah)), [(4, 43), (5, 6)]);
  });

  test('ما لا إحالة له أو سورته مجهولة يُترك', () {
    expect(AyahQuote.extract('﴿آية بلا إحالة﴾ والسلام'), isEmpty);
    expect(AyahQuote.extract('﴿نص﴾ [سورة مجهولة: 5]'), isEmpty);
  });
}
