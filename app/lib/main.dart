import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:just_audio_background/just_audio_background.dart';
import 'package:just_audio_media_kit/just_audio_media_kit.dart';
import 'package:provider/provider.dart';

import 'core/constants.dart';
import 'core/theme.dart';
import 'screens/splash_screen.dart';
import 'services/download_service.dart';
import 'services/player_controller.dart';
import 'services/storage_service.dart';
import 'state/library_state.dart';
import 'state/settings_state.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  await _initAudioBackend();
  await StorageService.init();
  await PlayerController.instance.initAudioSession();

  runApp(const AyatAhkamApp());
}

/// تهيئة طبقة الصوت حسب المنصّة.
Future<void> _initAudioBackend() async {
  if (!kIsWeb && (Platform.isWindows || Platform.isLinux)) {
    JustAudioMediaKit.ensureInitialized(windows: true, linux: true);
    return;
  }
  if (!kIsWeb && (Platform.isAndroid || Platform.isIOS)) {
    try {
      await JustAudioBackground.init(
        androidNotificationChannelId: 'com.rashidi.ayat_ahkam.audio',
        androidNotificationChannelName: 'تشغيل الحلقات',
        // قناع أبيض على شفاف — الأيقونة الملوّنة تظهر مربّعاً أبيض.
        androidNotificationIcon: 'drawable/ic_notification',
        androidNotificationOngoing: true,
        androidStopForegroundOnPause: true,
      );
    } catch (e) {
      debugPrint('تعذّرت تهيئة التشغيل في الخلفية: $e');
    }
  }
}

SystemUiOverlayStyle _overlayFor(Brightness icons) => SystemUiOverlayStyle(
      statusBarColor: Colors.transparent,
      statusBarIconBrightness: icons,
      // iOS يصف سطوع الخلفية لا الأيقونات.
      statusBarBrightness:
          icons == Brightness.dark ? Brightness.light : Brightness.dark,
      systemNavigationBarColor: Colors.transparent,
      systemNavigationBarIconBrightness: icons,
    );

class AyatAhkamApp extends StatelessWidget {
  const AyatAhkamApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => SettingsState()),
        ChangeNotifierProvider(create: (_) => LibraryState()..load()),
        ChangeNotifierProvider.value(value: PlayerController.instance),
        ChangeNotifierProvider.value(value: DownloadService.instance),
      ],
      child: Consumer<SettingsState>(
        builder: (context, settings, _) => MaterialApp(
          title: AppConstants.appName,
          debugShowCheckedModeBanner: false,
          theme: AppTheme.light(),
          darkTheme: AppTheme.dark(),
          themeMode: settings.themeMode,
          locale: const Locale('ar'),
          supportedLocales: const [Locale('ar'), Locale('en')],
          localizationsDelegates: const [
            GlobalMaterialLocalizations.delegate,
            GlobalWidgetsLocalizations.delegate,
            GlobalCupertinoLocalizations.delegate,
          ],
          builder: (context, child) => AnnotatedRegion<SystemUiOverlayStyle>(
            // أيقونات شريط الحالة تتبع المظهر، ولو أُعيد فتح التطبيق.
            value: Theme.of(context).brightness == Brightness.dark
                ? _overlayFor(Brightness.light)
                : _overlayFor(Brightness.dark),
            child: Directionality(
              textDirection: TextDirection.rtl,
              child: child ?? const SizedBox.shrink(),
            ),
          ),
          home: const SplashScreen(),
        ),
      ),
    );
  }
}
