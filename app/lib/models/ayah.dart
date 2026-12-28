import '../core/arabic.dart';

/// أسماء السور بترتيب المصحف؛ يُؤخذ منها رقم السورة لترتيب الفهرس.
const List<String> surahNames = [
  'الفاتحة', 'البقرة', 'آل عمران', 'النساء', 'المائدة', 'الأنعام', 'الأعراف',
  'الأنفال', 'التوبة', 'يونس', 'هود', 'يوسف', 'الرعد', 'إبراهيم', 'الحجر',
  'النحل', 'الإسراء', 'الكهف', 'مريم', 'طه', 'الأنبياء', 'الحج', 'المؤمنون',
  'النور', 'الفرقان', 'الشعراء', 'النمل', 'القصص', 'العنكبوت', 'الروم',
  'لقمان', 'السجدة', 'الأحزاب', 'سبأ', 'فاطر', 'يس', 'الصافات', 'ص', 'الزمر',
  'غافر', 'فصلت', 'الشورى', 'الزخرف', 'الدخان', 'الجاثية', 'الأحقاف', 'محمد',
  'الفتح', 'الحجرات', 'ق', 'الذاريات', 'الطور', 'النجم', 'القمر', 'الرحمن',
  'الواقعة', 'الحديد', 'المجادلة', 'الحشر', 'الممتحنة', 'الصف', 'الجمعة',
  'المنافقون', 'التغابن', 'الطلاق', 'التحريم', 'الملك', 'القلم', 'الحاقة',
  'المعارج', 'نوح', 'الجن', 'المزمل', 'المدثر', 'القيامة', 'الإنسان',
  'المرسلات', 'النبأ', 'النازعات', 'عبس', 'التكوير', 'الانفطار', 'المطففين',
  'الانشقاق', 'البروج', 'الطارق', 'الأعلى', 'الغاشية', 'الفجر', 'البلد',
  'الشمس', 'الليل', 'الضحى', 'الشرح', 'التين', 'العلق', 'القدر', 'البينة',
  'الزلزلة', 'العاديات', 'القارعة', 'التكاثر', 'العصر', 'الهمزة', 'الفيل',
  'قريش', 'الماعون', 'الكوثر', 'الكافرون', 'النصر', 'المسد', 'الإخلاص',
  'الفلق', 'الناس',
];

/// آية مقتبسة في النص مع إحالتها: ﴿…﴾ [البقرة: 183].
class AyahQuote {
  const AyahQuote({
    required this.text,
    required this.surah,
    required this.ayah,
    required this.lastAyah,
  });

  final String text;

  /// رقم السورة في المصحف (١–١١٤).
  final int surah;

  /// رقم الآية (أول المدى إن كانت الإحالة إلى مدى).
  final int ayah;

  /// آخر المدى، ويساوي [ayah] في الإحالة إلى آية واحدة.
  final int lastAyah;

  static final RegExp _pattern =
      RegExp(r'﴿([^﴾]+)﴾\s*\[([^\]:]+):\s*(\d+)(?:\s*[-–]\s*(\d+))?[^\]]*\]');

  static final Map<String, int> _surahByName = {
    for (final (i, name) in surahNames.indexed) normalizeArabic(name): i + 1,
  };

  /// يستخرج الآيات المُحالة من فقرة. ما لا إحالة له، أو اسم سورته غير
  /// معروف، يُترك: لا موضع له في ترتيب المصحف.
  static List<AyahQuote> extract(String paragraph) => [
        for (final m in _pattern.allMatches(paragraph))
          if (_surahByName[normalizeArabic(m.group(2)!)] case final int surah)
            AyahQuote(
              text: m.group(1)!.trim(),
              surah: surah,
              ayah: int.parse(m.group(3)!),
              lastAyah: int.parse(m.group(4) ?? m.group(3)!),
            ),
      ];
}

/// موضع ورود آية داخل حلقة.
class AyahOccurrence {
  const AyahOccurrence({
    required this.episodeId,
    required this.episodeNumber,
    required this.paragraphIndex,
    required this.start,
    required this.context,
  });

  final String episodeId;
  final int episodeNumber;
  final int paragraphIndex;

  /// موضعها بالثواني داخل الحلقة.
  final double start;

  /// نص الفقرة التي وردت فيها، لعرضه كسياق.
  final String context;
}

/// آية وردت في السلسلة، مع كل مواضع ورودها.
class AyahEntry {
  AyahEntry({
    required this.surah,
    required this.ayah,
    required this.lastAyah,
    required this.text,
    required this.occurrences,
  });

  final int surah;
  final int ayah;

  /// آخر آية يشملها [text].
  final int lastAyah;

  /// أطول ما اقتُبس منها؛ فالشيخ يعيد أجزاء الآية أثناء شرحها.
  final String text;
  final List<AyahOccurrence> occurrences;

  int get count => occurrences.length;
  String get surahName => surahNames[surah - 1];

  /// أرقام الحلقات التي وردت فيها، مرتّبة وبلا تكرار.
  List<int> get episodeNumbers =>
      occurrences.map((o) => o.episodeNumber).toSet().toList()..sort();

  late final String normalized =
      '${normalizeArabic('سورة $surahName $ayah')} ${normalizeArabic(text)}';
}
