import React, { useState, useEffect } from 'react';
import { View, StyleSheet, FlatList, TextInput, KeyboardAvoidingView, Platform } from 'react-native';
import { Card, Text, Button, IconButton } from 'react-native-paper';
import { useRoute } from '@react-navigation/native';
import api from '../api/client';

export default function ChatScreen() {
  const route = useRoute<any>();
  const caseId = route.params?.caseId;
  const [thread, setThread] = useState<any>(null);
  const [messages, setMessages] = useState<any[]>([]);
  const [body, setBody] = useState('');
  const [sending, setSending] = useState(false);
  const [lastMsgId, setLastMsgId] = useState(0);

  // Get or create chat thread for the case
  useEffect(() => {
    if (!caseId) return;
    api.client.get(`/chat/threads/?case=${caseId}`).then(r => {
      const t = (r.data.results || [])[0];
      if (t) {
        setThread(t);
        loadMessages(t.id);
      }
    }).catch(() => {});
  }, [caseId]);

  const loadMessages = (threadId: number) => {
    api.client.get(`/chat/threads/${threadId}/messages/?after=${lastMsgId}`).then(r => {
      const newMsgs = r.data;
      if (newMsgs.length > 0) {
        setMessages(prev => [...prev, ...newMsgs]);
        setLastMsgId(newMsgs[newMsgs.length - 1].id);
      }
    });
  };

  // Poll for new messages every 10s
  useEffect(() => {
    if (!thread) return;
    const interval = setInterval(() => loadMessages(thread.id), 10000);
    return () => clearInterval(interval);
  }, [thread, lastMsgId]);

  const send = async () => {
    if (!body.trim() || !thread) return;
    setSending(true);
    try {
      const r = await api.client.post(`/chat/threads/${thread.id}/send/`, { body: body.trim() });
      setMessages(prev => [...prev, r.data]);
      setBody('');
      setLastMsgId(r.data.id);
    } catch (e: any) {
      alert(e?.response?.data?.detail || 'Failed to send');
    } finally {
      setSending(false);
    }
  };

  return (
    <KeyboardAvoidingView style={styles.container} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <FlatList
        data={messages}
        keyExtractor={(item) => String(item.id)}
        inverted={false}
        renderItem={({ item }) => {
          const isCustomer = item.sender_role === 'customer';
          return (
            <View style={[styles.msgRow, isCustomer ? styles.msgRowRight : styles.msgRowLeft]}>
              <View style={[styles.bubble, isCustomer ? styles.bubbleRight : styles.bubbleLeft]}>
                <Text style={styles.msgBody}>{item.body}</Text>
                <Text style={styles.msgTime}>{new Date(item.created_at).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })}</Text>
              </View>
            </View>
          );
        }}
        ListEmptyComponent={<Text style={styles.empty}>No messages yet. Start the conversation.</Text>}
      />
      <View style={styles.inputRow}>
        <TextInput
          style={styles.input}
          value={body}
          onChangeText={setBody}
          placeholder="Type your message…"
          multiline
        />
        <IconButton icon="send" onPress={send} loading={sending} disabled={!body.trim()} iconColor="#1F4E79" />
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F7FA' },
  msgRow: { flexDirection: 'row', marginHorizontal: 12, marginVertical: 4 },
  msgRowLeft: { justifyContent: 'flex-start' },
  msgRowRight: { justifyContent: 'flex-end' },
  bubble: { maxWidth: '75%', padding: 10, borderRadius: 12 },
  bubbleLeft: { backgroundColor: '#FFFFFF', borderBottomLeftRadius: 2 },
  bubbleRight: { backgroundColor: '#1F4E79', borderBottomRightRadius: 2 },
  msgBody: { fontSize: 14, color: '#1A2333' },
  msgTime: { fontSize: 10, color: '#6C757D', marginTop: 2, textAlign: 'right' },
  empty: { textAlign: 'center', color: '#6C757D', marginTop: 32 },
  inputRow: { flexDirection: 'row', alignItems: 'center', backgroundColor: '#FFFFFF', borderTopWidth: 1, borderTopColor: '#EEE', paddingHorizontal: 8 },
  input: { flex: 1, minHeight: 40, maxHeight: 100, paddingHorizontal: 12, fontSize: 14 },
});
