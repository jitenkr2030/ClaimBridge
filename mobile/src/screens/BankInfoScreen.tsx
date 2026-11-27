import React, { useState } from 'react';
import { View, StyleSheet, ScrollView, Alert } from 'react-native';
import { Card, Text, Button, TextInput, Title, Modal, Portal } from 'react-native-paper';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '../api/client';

export default function BankInfoScreen() {
  const qc = useQueryClient();
  const [showAdd, setShowAdd] = useState(false);
  const [bankName, setBankName] = useState('');
  const [accountNumber, setAccountNumber] = useState('');
  const [ifsc, setIfsc] = useState('');
  const [accountType, setAccountType] = useState('savings');

  const { data, isLoading } = useQuery({
    queryKey: ['bankAccounts'],
    queryFn: () => api.client.get('/customers/bank-accounts/').then(r => r.data),
  });

  const addMutation = useMutation({
    mutationFn: (data: any) => api.client.post('/customers/bank-accounts/', data),
    onSuccess: () => {
      setShowAdd(false);
      setBankName(''); setAccountNumber(''); setIfsc('');
      qc.invalidateQueries({ queryKey: ['bankAccounts'] });
      Alert.alert('Saved', 'Bank account added (encrypted at rest).');
    },
    onError: (e: any) => Alert.alert('Error', e?.response?.data?.detail || 'Failed to save'),
  });

  return (
    <ScrollView style={styles.container}>
      <Card style={styles.noticeCard}>
        <Card.Content>
          <Text style={styles.noticeTitle}>Your bank accounts are encrypted</Text>
          <Text style={styles.noticeBody}>Account numbers are AES-encrypted at rest. Only the last 4 digits are shown in lists. Full account numbers are decrypted only when needed for case work, with every decryption audit-logged.</Text>
        </Card.Content>
      </Card>

      <Title style={styles.sectionTitle}>Linked Bank Accounts</Title>
      {(data?.results || []).map((acc: any) => (
        <Card key={acc.id} style={styles.card}>
          <Card.Content>
            <View style={styles.row}>
              <Text style={styles.bankName}>{acc.bank_name}</Text>
              {acc.is_primary ? <Text style={styles.primaryBadge}>PRIMARY</Text> : null}
            </View>
            <Text style={styles.acctNo}>{acc.account_number_masked}</Text>
            <Text style={styles.ifsc}>IFSC: {acc.ifsc || '—'}</Text>
            <Text style={styles.type}>{acc.account_type}</Text>
            {acc.is_lien_marked ? <Text style={styles.warning}>⚠ Lien marked</Text> : null}
            {acc.is_frozen ? <Text style={styles.warning}>⚠ Account frozen</Text> : null}
          </Card.Content>
        </Card>
      ))}
      {(data?.results || []).length === 0 && (
        <Card style={styles.empty}><Card.Content><Text style={{ textAlign: 'center', color: '#6C757D' }}>No bank accounts linked yet.</Text></Card.Content></Card>
      )}

      <Button mode="contained" onPress={() => setShowAdd(true)} style={styles.addBtn} buttonColor="#1F4E79">Add Bank Account</Button>

      <Portal>
        <Modal visible={showAdd} onDismiss={() => setShowAdd(false)} contentContainerStyle={styles.modal}>
          <Title>Add Bank Account</Title>
          <TextInput label="Bank Name" value={bankName} onChangeText={setBankName} style={styles.input} />
          <TextInput label="Account Number" value={accountNumber} onChangeText={setAccountNumber} style={styles.input} keyboardType="numeric" />
          <TextInput label="IFSC" value={ifsc} onChangeText={setIfsc} style={styles.input} autoCapitalize="characters" />
          <View style={{ flexDirection: 'row', justifyContent: 'flex-end', marginTop: 8 }}>
            <Button onPress={() => setShowAdd(false)}>Cancel</Button>
            <Button mode="contained" onPress={() => addMutation.mutate({
              bank_name: bankName, account_number_plain: accountNumber,
              ifsc: ifsc.toUpperCase(), account_type: accountType, is_primary: false,
            })} loading={addMutation.isPending}>Save</Button>
          </View>
        </Modal>
      </Portal>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F7FA' },
  noticeCard: { margin: 16, backgroundColor: '#E7F1FF' },
  noticeTitle: { fontSize: 14, color: '#1F4E79', fontWeight: '600' },
  noticeBody: { fontSize: 12, color: '#1A2333', marginTop: 4 },
  sectionTitle: { fontSize: 16, marginHorizontal: 16, marginBottom: 8, color: '#1F4E79' },
  card: { marginHorizontal: 16, marginBottom: 8 },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  bankName: { fontSize: 16, fontWeight: '600', color: '#1F4E79' },
  primaryBadge: { fontSize: 10, backgroundColor: '#1F4E79', color: '#FFF', paddingHorizontal: 6, paddingVertical: 2, borderRadius: 4 },
  acctNo: { fontSize: 14, fontFamily: 'monospace', marginTop: 4 },
  ifsc: { fontSize: 12, color: '#6C757D', marginTop: 2 },
  type: { fontSize: 11, color: '#6C757D', marginTop: 2 },
  warning: { fontSize: 11, color: '#DC3545', marginTop: 4, fontWeight: '600' },
  empty: { margin: 16 },
  addBtn: { marginHorizontal: 16, marginBottom: 24, paddingVertical: 4 },
  modal: { backgroundColor: 'white', padding: 20, margin: 20, borderRadius: 8 },
  input: { marginBottom: 8 },
});
