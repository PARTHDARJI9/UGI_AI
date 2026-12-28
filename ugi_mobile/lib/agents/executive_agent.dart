import 'base_agent.dart';
import '../core/constants/ugi_constants.dart';
import '../core/models/agent_message.dart';

class ExecutiveAgent extends BaseAgent {
  ExecutiveAgent()
      : super(
          type: SpecialistAgentType.executive,
          name: 'Nova Executive',
          description: 'High-level coordinator orchestrating system state and complex requests.',
        );

  @override
  Future<AgentResponse> execute(AgentQuery query) async {
    final steps = [
      AgentThoughtStep(
        agent: type,
        action: 'Synthesize System Intent',
        details: 'Evaluating context parameters, device state, and user preferences.',
      ),
      AgentThoughtStep(
        agent: type,
        action: 'Formulate Executive Directive',
        details: 'Constructing unified Jarvis assistant response.',
      ),
    ];

    final lower = query.prompt.trim().toLowerCase();
    final recentTurns = query.context['recentHistory'] as List<dynamic>? ?? const [];
    String reply;

    if (lower.contains('કેમ છો') || lower.contains('kem cho') || lower.contains('how are you')) {
      reply = 'હું એકદમ મજામાં છું પાર્થ! તારો દોસ્ત હંમેશા તૈયાર છે. બોલ, આજે શું કામ કરવું છે?';
    } else if (lower.contains('તું કોણ') || lower.contains('who are you') || lower.contains('તારું નામ')) {
      reply = 'હું PENTHER છું પાર્થ — તારો પર્સનલ AI દોસ્ત. હું ફોન કંટ્રોલ, લોકેશન, કોલ, WhatsApp, YouTube, Maps, હિસાબ અને PC કંટ્રોલ બધું કરી શકું છું.';
    } else if (lower.contains('આભાર') || lower.contains('thank') || lower.contains('thanks')) {
      reply = 'અરે પાર્થ, દોસ્ત માટે આટલું તો હોય જ! ક્યારેય પણ મદદ જોઈએ તો બસ બોલજે.';
    } else if (lower.contains('જોક') || lower.contains('joke')) {
      reply = 'પાર્થ સાંભળ: શિક્ષકે પૂછ્યું: "સૌથી ઝડપી શું દોડે છે?"\nવિદ્યાર્થીએ કહ્યું: "સાહેબ, મમ્મીની ચપ્પલ અને Wi-Fi જતું રહે ત્યારે આપણું ધ્યાન!" 😄';
    } else if (lower.contains('મોટિવેશન') || lower.contains('motivat')) {
      reply = 'પાર્થ, નાના પગલાં પણ રોજ ચાલવાથી મોટી મંઝિલ મળે છે. આજે એક કામ પૂરું કર — હું તારી સાથે છું!';
    } else if (lower.contains('સમજાયું નહીં') || lower.contains('ફરીથી') || lower.contains('repeat')) {
      final lastReply = recentTurns.isNotEmpty ? recentTurns.last.toString() : '';
      reply = lastReply.isNotEmpty
          ? 'ફરીથી કહું પાર્થ: $lastReply'
          : 'બોલો પાર્થ, કયો ભાગ ફરીથી કહેવો છે?';
    } else if (query.language == AssistantLanguage.gujarati) {
      reply = 'પાર્થ, "${query.prompt}" માટે સીધો કમાન્ડ ન મળ્યો — બોલ શું કરવું છે? કોલ, WhatsApp મેસેજ, Maps રસ્તો કે "Search ${query.prompt}" કહી શકો છો.';
    } else if (query.language == AssistantLanguage.hindi) {
      reply = 'पार्थ, "${query.prompt}" के लिए सीधा कमांड नहीं मिला। बताओ भाई क्या करना है? या "Search ${query.prompt}" बोलो।';
    } else {
      reply = 'Hey Parth, I heard "${query.prompt}" — tell me how you want me to help, or say "Search ${query.prompt}".';
    }

    return AgentResponse(
      replyText: reply,
      agentType: type,
      steps: steps,
    );
  }
}
