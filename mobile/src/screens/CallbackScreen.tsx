import React, { useState } from 'react';
import { View, StyleSheet, ScrollView, Alert } from 'react-native';
import { Card, Text, Button, TextInput, Title } from 'react-native-paper';
import { useMutation } from '@tanstack/react-query';
import api from '../api/client';
import { useNavigation } from '@react-navigation/native';

export default function CallbackScreen() {
  const navigation = useNavigation<any>();
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [preferredTime, setPreferredTime] = useState('');
  const [topic, setTopic] = useState('');

  const mutation = useMutation({
    mutationFn: (data: any) => api.client.post('/support/callbacks/', data),
    onSuccess: () => {
      Alert.alert('Callback Scheduled', 'Our team will call you at the preferred time.');
      navigation.goBack();
    },
    onError: (e: any) => Alert.alert('Error', e?.response?.data?.detail || 'Failed to request callback'),
  });

  const submit = () => {
    if (!name.trim() || !phone.trim() || !preferredTime.trim()) {
      Alert.alert('Missing', 'Please fill name, phone, and preferred time.');
      return;
    }
    mutation.mutate({
      customer_name: name,
      phone: phone,
      preferred_time: preferredTime,
      topic,
    });
  };

  return (
    <ScrollView style={styles.container}>
      <Card style={styles.card}>
        <Card.Content>
          <Title style={styles.title}>Request a Callback</Title>
          <Text style={styles.help}>Our support team will call you back within 1 business day of your preferred time.</Text>
          <TextInput label="Your Name" value={name} onChangeText={setName} style={styles.input} />
          <TextInput label="Phone Number" value={phone} onChangeText={setPhone} style={styles.input} keyboardType="phone-pad" />
          <TextInput label="Preferred Time (YYYY-MM-DD HH:MM)" value={preferredTime} onChangeText={setPreferredTime} style={styles.input} placeholder="2026-12-15 14:30" />
          <TextInput label="Topic (optional)" value={topic} onChangeText={setTopic} style={styles.input} placeholder="What would you like to discuss?" multiline />
          <Button mode="contained" onPress={submit} loading={mutation.isPending} style={styles.btn} buttonColor="#1F4E79">Request Callback</Button>
        </Card.Content>
      </Card>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F7FA' },
  card: { margin: 16 },
  title: { fontSize: 18, color: '#1F4E79' },
  help: { fontSize: 12, color: '#6C757D', marginBottom: 12 },
  input: { marginBottom: 8 },
  btn: { marginTop: 12, paddingVertical: 4 },
});
