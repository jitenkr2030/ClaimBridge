import React, { useState } from 'react';
import { View, StyleSheet, TextInput, Text, TouchableOpacity, Alert } from 'react-native';
import { Button, Title, Paragraph } from 'react-native-paper';
import { useNavigation } from '@react-navigation/native';
import { useAuth } from '../context/AuthContext';

export default function PhoneScreen() {
  const [phone, setPhone] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigation = useNavigation<any>();

  const formatPhone = (input: string) => {
    const digits = input.replace(/\D/g, '').slice(0, 10);
    return digits;
  };

  const handleSubmit = async () => {
    if (phone.length !== 10) {
      Alert.alert('Invalid number', 'Please enter a 10-digit Indian mobile number.');
      return;
    }
    setLoading(true);
    try {
      const fullPhone = '+91' + phone;
      await login(fullPhone);
      navigation.navigate('Otp', { phone: fullPhone });
    } catch (e: any) {
      Alert.alert('Error', e?.response?.data?.detail || 'Failed to send OTP. Try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Title style={styles.title}>ClaimBridge</Title>
        <Paragraph style={styles.subtitle}>Your Problem. Our Responsibility.</Paragraph>
      </View>
      <View style={styles.form}>
        <Text style={styles.label}>Mobile Number</Text>
        <View style={styles.phoneInput}>
          <Text style={styles.prefix}>+91</Text>
          <TextInput
            style={styles.input}
            value={phone}
            onChangeText={(t) => setPhone(formatPhone(t))}
            placeholder="9876543210"
            keyboardType="numeric"
            maxLength={10}
            autoFocus
          />
        </View>
        <Button
          mode="contained"
          onPress={handleSubmit}
          loading={loading}
          disabled={loading || phone.length !== 10}
          style={styles.button}
        >
          Send OTP
        </Button>
        <Text style={styles.terms}>
          By continuing, you agree to our Terms of Service and Privacy Policy
          (DPDP Act 2023 compliant).
        </Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: 24, justifyContent: 'center', backgroundColor: '#FFFFFF' },
  header: { alignItems: 'center', marginBottom: 40 },
  title: { fontSize: 28, fontWeight: '700', color: '#1F4E79' },
  subtitle: { color: '#6C757D', fontSize: 14 },
  form: {},
  label: { fontSize: 14, color: '#1A2333', marginBottom: 8, fontWeight: '500' },
  phoneInput: { flexDirection: 'row', alignItems: 'center', borderWidth: 1, borderColor: '#DDD', borderRadius: 8, marginBottom: 16 },
  prefix: { paddingHorizontal: 16, fontSize: 16, color: '#1F4E79', fontWeight: '600' },
  input: { flex: 1, fontSize: 16, paddingVertical: 12, color: '#1A2333' },
  button: { backgroundColor: '#1F4E79', paddingVertical: 6 },
  terms: { marginTop: 16, fontSize: 12, color: '#6C757D', textAlign: 'center' },
});
