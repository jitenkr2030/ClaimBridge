import React, { useState } from 'react';
import { View, StyleSheet, ScrollView } from 'react-native';
import { Card, Text, Button, TextInput, Title, RadioButton } from 'react-native-paper';
import { useMutation } from '@tanstack/react-query';
import api from '../api/client';
import { useRoute, useNavigation } from '@react-navigation/native';

export default function FeedbackScreen() {
  const route = useRoute<any>();
  const navigation = useNavigation<any>();
  const caseId = route.params?.caseId;
  const [feedbackType, setFeedbackType] = useState('case_closure');
  const [rating, setRating] = useState(5);
  const [subject, setSubject] = useState('');
  const [body, setBody] = useState('');
  const [wouldRecommend, setWouldRecommend] = useState<'yes' | 'no' | null>(null);

  const mutation = useMutation({
    mutationFn: (data: any) => api.client.post('/customers/feedback/', data),
    onSuccess: () => {
      alert('Thank you for your feedback!');
      navigation.goBack();
    },
    onError: (e: any) => alert(e?.response?.data?.detail || 'Submission failed'),
  });

  const submit = () => {
    if (!body.trim()) {
      alert('Please share your feedback');
      return;
    }
    mutation.mutate({
      feedback_type: feedbackType,
      rating,
      subject: subject || `Feedback on case ${caseId}`,
      body,
      would_recommend: wouldRecommend === 'yes',
      case: caseId,
    });
  };

  return (
    <ScrollView style={styles.container}>
      <Card style={styles.card}>
        <Card.Content>
          <Title style={styles.title}>Share Your Feedback</Title>
          <Text style={styles.label}>Feedback type</Text>
          <RadioButton.Group onValueChange={setFeedbackType} value={feedbackType}>
            <View style={styles.radioRow}>
              <RadioButton.Item label="Case Closure" value="case_closure" style={styles.radioItem} />
              <RadioButton.Item label="Service Quality" value="service_quality" style={styles.radioItem} />
            </View>
            <View style={styles.radioRow}>
              <RadioButton.Item label="Complaint" value="complaint" style={styles.radioItem} />
              <RadioButton.Item label="Testimonial" value="testimonial" style={styles.radioItem} />
            </View>
          </RadioButton.Group>

          <Text style={styles.label}>Overall rating</Text>
          <View style={styles.starsRow}>
            {[1, 2, 3, 4, 5].map(n => (
              <Button key={n} onPress={() => setRating(n)} textColor={n <= rating ? '#FD7E14' : '#CCC'}>
                {'★'.repeat(1)}
              </Button>
            ))}
            <Text style={styles.starsValue}>{rating}/5</Text>
          </View>

          <Text style={styles.label}>Subject</Text>
          <TextInput style={styles.input} value={subject} onChangeText={setSubject} placeholder="Brief summary" />

          <Text style={styles.label}>Your feedback</Text>
          <TextInput style={[styles.input, { minHeight: 100 }]} value={body} onChangeText={setBody} multiline placeholder="Tell us about your experience…" />

          <Text style={styles.label}>Would you recommend ClaimBridge?</Text>
          <RadioButton.Group onValueChange={(v) => setWouldRecommend(v as any)} value={wouldRecommend || ''}>
            <View style={styles.radioRow}>
              <RadioButton.Item label="Yes" value="yes" style={styles.radioItem} />
              <RadioButton.Item label="No" value="no" style={styles.radioItem} />
            </View>
          </RadioButton.Group>

          <Button mode="contained" onPress={submit} loading={mutation.isPending} style={styles.submitBtn}>
            Submit Feedback
          </Button>
        </Card.Content>
      </Card>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F7FA' },
  card: { margin: 16 },
  title: { fontSize: 18, color: '#1F4E79' },
  label: { fontSize: 13, color: '#6C757D', marginTop: 12, marginBottom: 4 },
  radioRow: { flexDirection: 'row' },
  radioItem: { flex: 1 },
  starsRow: { flexDirection: 'row', alignItems: 'center' },
  starsValue: { fontSize: 16, fontWeight: '600', color: '#FD7E14', marginLeft: 12 },
  input: { borderWidth: 1, borderColor: '#DDD', borderRadius: 6, paddingHorizontal: 10, paddingVertical: 8, marginBottom: 8 },
  submitBtn: { backgroundColor: '#1F4E79', marginTop: 16, paddingVertical: 4 },
});
