import 'package:flutter_test/flutter_test.dart';
import 'package:ugi_mobile/main.dart';

void main() {
  testWidgets('UGI Mobile App initial smoke test', (WidgetTester tester) async {
    await tester.pumpWidget(const UgiMobileApp());
    expect(find.byType(UgiMobileApp), findsOneWidget);
  });
}
