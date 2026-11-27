import React, { useState, useRef, useEffect } from 'react';
import { View, StyleSheet, TextInput, Text, Alert } from 'react-native';
import { Button, Title, Paragraph } from 'react-native-paper';
import { useRoute, useNavigation } from '@react-navigation/native';
import { useAuth } from '../context/AuthContext';

export default function OtpScreen() {
  const route = useRoute<any>();
  const navigation = useNavigation<any>();
  const phone = route.params?.phone || '';
  const [code, setCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [resendIn, setResendIn] = useState(60);
  const { verifyOtp } = useAuth();

  useEffect(() => {
    if (resendIn > 0) {
      const t = setTimeout(() => setResendIn((s) => s - 1), 1000);
      return () => clearTimeout(t);
    }
  }, [resendIn]);

  const handleVerify = async () => {
    if (code.length !== 6) {
      Alert.alert('Invalid OTP', 'Please enter the 6-digit code.');
      return;
    }
    setLoading(true);
    try {
      const result = await verifyOtp(phone, code);
      if (result.requiresMfa) {
        Alert.alert('MFA Required', 'Please complete MFA login via web portal.');
      }
      // On success, AuthContext updates isAuthenticated and AppNavigator switches.
    } catch (e: any) {
      Alert.alert('Verification failed',
        e?.response?.data?.detail || 'Invalid OTP. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleResend = async () => {
    if (resendIn > 0) return;
    try {
      const api = (await import('../api/client')).default;
      await api.requestOtp(phone);
      setResendIn(60);
    } catch (e: any) {
      Alert.alert('Error', e?.response?.data?.detail || 'Could not resend OTP.');
    }
  };

  return (
    <View style={styles.container}>
      <Title style={styles.title}>Verify OTP</Title>
      <Paragraph style={styles.subtitle}>
        Enter the 6-digit code sent to {phone}
      </Paragraph>
      <TextInput
        style={styles.input}
        value={code}
        onChangeText={(t) => setCode(t.replace(/\D/g, '').slice(0, 6))}
        placeholder="000000"
        keyboardType="numeric"
        maxLength={6}
        autoFocus
      />
      <Button mode="contained" onPress={handleVerify} loading={loading} style={styles.button}>
        Verify & Login
      </Button>
      <Button mode="text" onPress={handleResend} disabled={resendIn > 0}>
        {resendIn > 0 ? `Resend in ${resendIn}s` : 'Resend OTP'}
      </Button>
      <Button mode="text" onPress={() => navigation.navigate('Phone')} textColor="#6C757D">
        Change number
      </Button>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: 24, justifyContent: 'center', backgroundColor: '#FFFFFF' },
  title: { textAlign: 'center', fontSize: 24, color: '#1F4E79', marginBottom: 8 },
  subtitle: { textAlign: 'center', color: '#6C757D', marginBottom: 32 },
  input: {
    borderWidth: 1, borderColor: '#DDD', borderRadius: 8, padding: 16,
    fontSize: 24, textAlign: 'center', letterSpacing: 8, marginBottom: 16,
  },
  button: { backgroundColor: '#1F4E79', paddingVertical: 6, marginBottom: 8 },
});
