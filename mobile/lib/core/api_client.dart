import 'dart:convert';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:http/http.dart' as http;
import 'config.dart';

class ApiClient {
  static Future<Map<String, String>> _headers() async {
    final user = FirebaseAuth.instance.currentUser;
    final token = await user?.getIdToken();
    if (token == null) {
      throw Exception("Not authenticated");
    }
    return {
      "Content-Type": "application/json",
      "Authorization": "Bearer $token",
    };
  }

  static Future<dynamic> get(String path) async {
    final res = await http.get(
      Uri.parse("${AppConfig.apiBaseUrl}$path"),
      headers: await _headers(),
    );
    return _handleResponse(res);
  }

  static Future<dynamic> post(String path, [Map<String, dynamic>? body]) async {
    final res = await http.post(
      Uri.parse("${AppConfig.apiBaseUrl}$path"),
      headers: await _headers(),
      body: jsonEncode(body ?? const {}),
    );
    return _handleResponse(res);
  }

  static Future<dynamic> delete(String path) async {
    final res = await http.delete(
      Uri.parse("${AppConfig.apiBaseUrl}$path"),
      headers: await _headers(),
    );
    return _handleResponse(res);
  }

  static dynamic _handleResponse(http.Response res) {
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return res.body.isEmpty ? null : jsonDecode(res.body);
    }
    throw Exception("API ${res.statusCode}: ${res.body}");
  }
}
