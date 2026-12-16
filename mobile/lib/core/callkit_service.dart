import 'dart:convert';
import 'dart:io';
import 'package:device_info_plus/device_info_plus.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_callkit_incoming/entities/entities.dart';
import 'package:flutter_callkit_incoming/flutter_callkit_incoming.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'api_client.dart';

class IncomingCallPayload {
  final String serverUrl;
  final String token;
  final String modality;
  final String callerName;

  const IncomingCallPayload({
    required this.serverUrl,
    required this.token,
    required this.modality,
    required this.callerName,
  });
}

@pragma('vm:entry-point')
Future<void> firebaseMessagingBackgroundHandler(RemoteMessage message) async {
  await Firebase.initializeApp();
  if (message.data['type'] == 'INCOMING_AI_CALL') {
    await CallKitService.showNativeRingScreen(message.data);
  }
}

class CallKitService {
  static bool _listenerAttached = false;
  static Future<void> Function(IncomingCallPayload)? _onAccept;
  static String? _lastHandledToken;

  static Future<({String id, String name})> getDeviceMeta() async {
    final prefs = await SharedPreferences.getInstance();
    String? installId = prefs.getString('aiva_device_install_id');
    if (installId == null || installId.isEmpty) {
      installId = DateTime.now().microsecondsSinceEpoch.toRadixString(36);
      await prefs.setString('aiva_device_install_id', installId);
    }
    if (Platform.isAndroid) {
      final info = await DeviceInfoPlugin().androidInfo;
      final label = '${info.manufacturer} ${info.model}'.trim();
      final clean = info.model.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]'), '');
      return (id: '$clean-$installId', name: label);
    }
    return (id: 'device-$installId', name: 'Mobile Device');
  }

  static Future<void> initialize({
    required Future<void> Function(IncomingCallPayload) onCallAccepted,
  }) async {
    _onAccept = onCallAccepted;

    if (!_listenerAttached) {
      _listenerAttached = true;
      FlutterCallkitIncoming.onEvent.listen((CallEvent? event) async {
        switch (event) {
          case CallEventActionCallAccept(:final callKitParams):
            final extra = _parseMap(callKitParams.extra);
            final serverUrl = extra['server_url']?.toString() ?? '';
            final token = extra['token']?.toString() ?? '';
            if (serverUrl.isNotEmpty && token.isNotEmpty && _lastHandledToken != token) {
              _lastHandledToken = token;
              await _onAccept?.call(
                IncomingCallPayload(
                  serverUrl: serverUrl,
                  token: token,
                  modality: extra['modality']?.toString() ?? 'audio',
                  callerName: extra['caller_name']?.toString() ?? 'AIVA',
                ),
              );
            }
            break;
          case CallEventActionCallDecline():
          case CallEventActionCallTimeout():
            await endAllCallUi();
            break;
          default:
            break;
        }
      });
    }

    FirebaseMessaging.onBackgroundMessage(firebaseMessagingBackgroundHandler);
    final fcm = FirebaseMessaging.instance;
    await fcm.requestPermission(alert: true, sound: true, badge: true);
    await syncDeviceToken();
    fcm.onTokenRefresh.listen(_registerToken);

    if (!await FlutterCallkitIncoming.canUseFullScreenIntent()) {
      await FlutterCallkitIncoming.requestFullIntentPermission();
    }

    FirebaseMessaging.onMessage.listen((RemoteMessage message) {
      if (message.data['type'] == 'INCOMING_AI_CALL') {
        showNativeRingScreen(message.data);
      }
    });
  }

  static Future<void> syncDeviceToken() async {
    try {
      final fcmToken = await FirebaseMessaging.instance.getToken();
      if (fcmToken != null) await _registerToken(fcmToken);
    } catch (e) {
      debugPrint('[FCM_SYNC_ERROR]: $e');
    }
  }

  static Future<void> _registerToken(String fcmToken) async {
    try {
      final meta = await getDeviceMeta();
      await ApiClient.post('/devices/register', {
        'device_id': meta.id,
        'device_name': meta.name,
        'fcm_token': fcmToken,
      });
    } catch (e) {
      debugPrint('[FCM_REGISTER_ERROR]: $e');
    }
  }

  static Future<void> unregisterCurrentDevice() async {
    try {
      final meta = await getDeviceMeta();
      await ApiClient.post('/devices/unregister', {'device_id': meta.id});
    } catch (e) {
      debugPrint('[FCM_UNREGISTER_ERROR]: $e');
    }
  }

  static Future<void> showNativeRingScreen(Map<String, dynamic> data) async {
    await endAllCallUi();
    final isVideo = data['modality'] == 'video_screenshare';
    final params = CallKitParams(
      id: data['call_id']?.toString() ?? DateTime.now().millisecondsSinceEpoch.toString(),
      nameCaller: data['caller_name']?.toString() ?? 'AIVA',
      appName: 'AIVA',
      handle: data['reason']?.toString() ?? 'AI Agent',
      type: isVideo ? 1 : 0,
      duration: 40000,
      extra: Map<String, dynamic>.from(data),
      android: const AndroidParams(
        ringtonePath: 'ringtone',
        backgroundColor: '#0F1115',
        actionColor: '#22C55E',
        textAccept: 'Attend',
        textDecline: 'Decline',
        isShowFullLockedScreen: true,
      ),
    );
    await FlutterCallkitIncoming.showCallkitIncoming(params);
  }

  static Future<void> endAllCallUi() async {
    try {
      await FlutterCallkitIncoming.endAllCalls();
    } catch (_) {}
  }

  static Map<String, dynamic> _parseMap(dynamic raw) {
    if (raw is Map) return Map<String, dynamic>.from(raw);
    if (raw is String && raw.isNotEmpty) {
      try {
        final decoded = jsonDecode(raw);
        if (decoded is Map) return Map<String, dynamic>.from(decoded);
      } catch (_) {}
    }
    return const {};
  }
}