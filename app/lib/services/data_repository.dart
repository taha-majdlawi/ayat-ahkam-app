import 'dart:convert';

import 'package:flutter/services.dart' show rootBundle;

import '../core/arabic.dart';
import '../core/constants.dart';
import '../models/ayah.dart';
import '../models/bookmark.dart';
import '../models/episode.dart';

/// مصدر بيانات الحلقات: الفهرس والنصوص الموقوتة والبحث فيها.
///
/// كل شيء محمّل من assets داخل التطبيق، فلا يحتاج اتصالاً بالإنترنت.
class DataRepository {
  DataRepository._();

  static final DataRepository instance = DataRepository._();

  EpisodeIndex? _index;
  final Map<String, EpisodeTranscript> _transcripts = {};
  bool _allTranscriptsLoaded = false;

  List<Episode> get episodes => _index?.episodes ?? const [];

  Episode? episodeById(String id) {
    for (final e in episodes) {
      if (e.id == id) return e;
    }
    return null;
  }

  Episode? episodeByNumber(int number) {
    for (final e in episodes) {
      if (e.number == number) return e;
    }
    return null;
  }

  /// الحلقة التالية في ترتيب السلسلة — لا بالرقم، فترقيم الحلقات قد تكون
  /// فيه فجوات، والاعتماد على الرقم يوقف
  /// التنقّل عند أول فجوة.
  Episode? episodeAfter(Episode episode) {
    final list = episodes;
    final i = list.indexWhere((e) => e.id == episode.id);
    return (i >= 0 && i + 1 < list.length) ? list[i + 1] : null;
  }

  Episode? episodeBefore(Episode episode) {
    final list = episodes;
    final i = list.indexWhere((e) => e.id == episode.id);
    return i > 0 ? list[i - 1] : null;
  }

  /// يحمّل فهرس الحلقات مرة واحدة.
  Future<EpisodeIndex> loadIndex() async {
    final cached = _index;
    if (cached != null) return cached;

    final raw = await rootBundle.loadString(AppConstants.episodesAsset);
    final parsed = EpisodeIndex.fromJson(
      jsonDecode(raw) as Map<String, dynamic>,
    );
    _index = parsed;
    return parsed;
  }

  /// يحمّل النص الموقوت لحلقة واحدة (مع تخزين مؤقت).
  Future<EpisodeTranscript> loadTranscript(String episodeId) async {
    final cached = _transcripts[episodeId];
    if (cached != null) return cached;

    final raw = await rootBundle.loadString(AppConstants.syncAsset(episodeId));
    final parsed = EpisodeTranscript.fromJson(
      jsonDecode(raw) as Map<String, dynamic>,
    );
    _transcripts[episodeId] = parsed;
    return parsed;
  }

  Future<void>? _loadingAll;

  /// يحمّل نصوص كل الحلقات؛ لازم للبحث الشامل وفهرس الآيات.
  /// الاستدعاءات المتزامنة تنتظر العملية نفسها بدل تكرارها.
  Future<void> loadAllTranscripts({
    void Function(int done, int total)? onProgress,
  }) {
    if (_allTranscriptsLoaded) return Future<void>.value();
    return _loadingAll ??= _loadAllTranscripts(onProgress)
      ..whenComplete(() => _loadingAll = null);
  }

  Future<void> _loadAllTranscripts(
      void Function(int done, int total)? onProgress) async {
    await loadIndex();
    final all = episodes;
    for (var i = 0; i < all.length; i++) {
      await loadTranscript(all[i].id);
      onProgress?.call(i + 1, all.length);
    }
    _allTranscriptsLoaded = true;
  }

  bool get isSearchReady => _allTranscriptsLoaded;

  /// بحث نصي شامل في كل الحلقات، يتجاهل التشكيل واختلاف الهمزات.
  ///
  /// [episodeFilter] يحصر البحث في حلقة واحدة إن مُرّر.
  List<SearchHit> search(
    String query, {
    String? episodeFilter,
    int limit = 300,
  }) {
    final needle = normalizeArabic(query);
    if (needle.isEmpty) return const [];

    final hits = <SearchHit>[];
    for (final episode in episodes) {
      if (episodeFilter != null && episode.id != episodeFilter) continue;
      final transcript = _transcripts[episode.id];
      if (transcript == null) continue;

      for (final paragraph in transcript.paragraphs) {
        var from = 0;
        while (true) {
          final at = paragraph.normalized.indexOf(needle, from);
          if (at < 0) break;
          final (start, end) =
              paragraph.norm.toOriginalRange(at, needle.length);
          hits.add(SearchHit(
            episodeId: episode.id,
            episodeNumber: episode.number,
            episodeTitle: episode.title,
            paragraphIndex: paragraph.index,
            start: paragraph.start,
            text: paragraph.text,
            matchStart: start,
            matchEnd: end,
          ));
          if (hits.length >= limit) return hits;
          from = at + needle.length;
        }
      }
    }
    return hits;
  }

  /// عدد مرات ورود كلمة في كل السلسلة (للإحصاءات).
  int countOccurrences(String query) {
    final needle = normalizeArabic(query);
    if (needle.isEmpty) return 0;
    var total = 0;
    for (final transcript in _transcripts.values) {
      for (final paragraph in transcript.paragraphs) {
        var from = 0;
        while (true) {
          final at = paragraph.normalized.indexOf(needle, from);
          if (at < 0) break;
          total++;
          from = at + needle.length;
        }
      }
    }
    return total;
  }

  /// النص الكامل لحلقة (للمشاركة أو النسخ).
  Future<String> loadPlainText(String episodeId) =>
      rootBundle.loadString(AppConstants.textAsset(episodeId));

  // ===== فهرس الآيات =====

  List<AyahEntry>? _ayat;

  /// الآيات المقتبسة بين ﴿﴾ مع إحالتها، بترتيب المصحف — فهو ما يبحث عنه
  /// المستمع في سلسلة تفسير. يحتاج أن تكون النصوص محمّلة
  /// (`loadAllTranscripts`).
  ///
  /// نجمع بالسورة والرقم لا باللفظ: الآية تُقتبس كاملة مرّة ومجزّأة مرّات.
  List<AyahEntry> ayat() {
    final cached = _ayat;
    if (cached != null) return cached;

    final occurrences = <(int, int), List<AyahOccurrence>>{};
    final longest = <(int, int), AyahQuote>{};

    for (final episode in episodes) {
      final transcript = _transcripts[episode.id];
      if (transcript == null) continue;

      for (final paragraph in transcript.paragraphs) {
        // الآية قد تُكرَّر في الفقرة الواحدة؛ تُعدّ الفقرة موضعاً واحداً.
        final seen = <(int, int)>{};
        for (final quote in AyahQuote.extract(paragraph.text)) {
          final key = (quote.surah, quote.ayah);
          final current = longest[key];
          if (current == null || quote.text.length > current.text.length) {
            longest[key] = quote;
          }
          if (!seen.add(key)) continue;
          occurrences.putIfAbsent(key, () => []).add(AyahOccurrence(
                episodeId: episode.id,
                episodeNumber: episode.number,
                paragraphIndex: paragraph.index,
                start: paragraph.start,
                context: paragraph.text,
              ));
        }
      }
    }

    final result = [
      for (final MapEntry(:key, :value) in occurrences.entries)
        AyahEntry(
          surah: key.$1,
          ayah: key.$2,
          lastAyah: longest[key]!.lastAyah,
          text: longest[key]!.text,
          occurrences: value,
        ),
    ]..sort((a, b) {
        final bySurah = a.surah.compareTo(b.surah);
        return bySurah != 0 ? bySurah : a.ayah.compareTo(b.ayah);
      });

    return _ayat = result;
  }
}
