import React, { useState } from 'react';
import { View, StyleSheet, TextInput, ScrollView } from 'react-native';
import { Button, Title, Paragraph } from 'react-native-paper';
import { useAuth } from '../context/AuthContext';

export default function OnboardingScreen() {
  const { pendingPhone, completeOnboarding } = useAuth();
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [email, setEmail] = useState('');
  const [preferredLanguage, setPreferredLanguage] = useState('en');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    if (!firstName.trim()) {
      alert('Please enter your first name');
      return;
    }
    setLoading(true);
    try {
      await completeOnboarding({
        phone: pendingPhone || '',
        first_name: firstName,
        last_name: lastName,
        email,
        preferred_language: preferredLanguage,
      });
    } catch (e: any) {
      alert(e?.response?.data?.detail || 'Onboarding failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScrollView style={styles.container}>
      <Title style={styles.title}>Complete Your Profile</Title>
      <Paragraph style={styles.subtitle}>Just a few details to set up your account.</Paragraph>
      <TextInput style={styles.input} placeholder="First Name *" value={firstName} onChangeText={setFirstName} />
      <TextInput style={styles.input} placeholder="Last Name" value={lastName} onChangeText={setLastName} />
      <TextInput style={styles.input} placeholder="Email (optional)" value={email} onChangeText={setEmail} keyboardType="email-address" autoCapitalize="none" />
      <View style={styles.langRow}>
        {['en', 'hi', 'mr', 'ta', 'te', 'kn'].map((l) => (
          <Button
            key={l}
            mode={preferredLanguage === l ? 'contained' : 'outlined'}
            onPress={() => setPreferredLanguage(l)}
            compact
            style={styles.langBtn}
          >
            {l.toUpperCase()}
          </Button>
        ))}
      </View>
      <Button mode="contained" onPress={handleSubmit} loading={loading} style={styles.button}>
        Complete Setup
      </Button>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: 24, backgroundColor: '#FFFFFF' },
  title: { fontSize: 24, color: '#1F4E79', marginBottom: 8 },
  subtitle: { color: '#6C757D', marginBottom: 24 },
  input: {
    borderWidth: 1, borderColor: '#DDD', borderRadius: 8, paddingHorizontal: 16,
    paddingVertical: 12, fontSize: 16, marginBottom: 12,
  },
  langRow: { flexDirection: 'row', flexWrap: 'wrap', marginBottom: 16 },
  langBtn: { marginRight: 8, marginBottom: 8 },
  button: { backgroundColor: '#1F4E79', paddingVertical: 6, marginTop: 8 },
});
