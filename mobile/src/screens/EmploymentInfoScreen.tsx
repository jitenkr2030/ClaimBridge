import React, { useState } from 'react';
import { View, StyleSheet, ScrollView, Alert } from 'react-native';
import { Card, Text, Button, TextInput, Title, Modal, Portal, RadioButton } from 'react-native-paper';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '../api/client';

export default function EmploymentInfoScreen() {
  const qc = useQueryClient();
  const [showAdd, setShowAdd] = useState(false);
  const [employerName, setEmployerName] = useState('');
  const [designation, setDesignation] = useState('');
  const [salary, setSalary] = useState('');
  const [employmentType, setEmploymentType] = useState('permanent');
  const [dateOfJoining, setDateOfJoining] = useState('');

  const { data } = useQuery({
    queryKey: ['employments'],
    queryFn: () => api.client.get('/labour/employments/').then(r => r.data),
  });

  const addMutation = useMutation({
    mutationFn: (data: any) => api.client.post('/labour/employments/', data),
    onSuccess: () => {
      setShowAdd(false);
      setEmployerName(''); setDesignation(''); setSalary(''); setDateOfJoining('');
      qc.invalidateQueries({ queryKey: ['employments'] });
      Alert.alert('Saved', 'Employment record added.');
    },
    onError: (e: any) => Alert.alert('Error', e?.response?.data?.detail || 'Failed to save'),
  });

  return (
    <ScrollView style={styles.container}>
      <Title style={styles.sectionTitle}>Employment History</Title>
      <Text style={styles.helpText}>Add your employment records. These are used when filing labour claims (unpaid salary, wrongful termination, gratuity, etc.).</Text>

      {(data?.results || []).map((emp: any) => (
        <Card key={emp.id} style={styles.card}>
          <Card.Content>
            <Text style={styles.employer}>{emp.employer_name}</Text>
            <Text style={styles.designation}>{emp.designation || '—'}</Text>
            <Text style={styles.dates}>
              {emp.date_of_joining || 'Start'} → {emp.is_currently_employed ? 'Present' : (emp.date_of_leaving || 'End')}
            </Text>
            <Text style={styles.salary}>Monthly salary: ₹{Number(emp.monthly_gross_salary || 0).toLocaleString('en-IN')}</Text>
            <Text style={styles.type}>{emp.employment_type}</Text>
            {emp.is_pf_applicable ? <Text style={styles.benefit}>PF applicable (UAN: {emp.pf_uan || '—'})</Text> : null}
            {emp.is_esi_applicable ? <Text style={styles.benefit}>ESI applicable</Text> : null}
          </Card.Content>
        </Card>
      ))}
      {(data?.results || []).length === 0 && (
        <Card style={styles.empty}><Card.Content><Text style={{ textAlign: 'center', color: '#6C757D' }}>No employment records added yet.</Text></Card.Content></Card>
      )}

      <Button mode="contained" onPress={() => setShowAdd(true)} style={styles.addBtn} buttonColor="#1F4E79">Add Employment</Button>

      <Portal>
        <Modal visible={showAdd} onDismiss={() => setShowAdd(false)} contentContainerStyle={styles.modal}>
          <Title>Add Employment Record</Title>
          <TextInput label="Employer Name" value={employerName} onChangeText={setEmployerName} style={styles.input} />
          <TextInput label="Designation" value={designation} onChangeText={setDesignation} style={styles.input} />
          <TextInput label="Monthly Gross Salary ₹" value={salary} onChangeText={setSalary} style={styles.input} keyboardType="numeric" />
          <TextInput label="Date of Joining (YYYY-MM-DD)" value={dateOfJoining} onChangeText={setDateOfJoining} style={styles.input} placeholder="2020-04-15" />
          <Text style={styles.label}>Employment type</Text>
          <RadioButton.Group onValueChange={setEmploymentType} value={employmentType}>
            <View style={styles.radioRow}>
              <RadioButton.Item label="Permanent" value="permanent" />
              <RadioButton.Item label="Contract" value="contract" />
            </View>
            <View style={styles.radioRow}>
              <RadioButton.Item label="Daily Wage" value="daily_wage" />
              <RadioButton.Item label="Piece Rate" value="piece_rate" />
            </View>
          </RadioButton.Group>
          <View style={{ flexDirection: 'row', justifyContent: 'flex-end', marginTop: 8 }}>
            <Button onPress={() => setShowAdd(false)}>Cancel</Button>
            <Button mode="contained" onPress={() => addMutation.mutate({
              employer_name: employerName, designation,
              monthly_gross_salary: parseFloat(salary) || 0,
              date_of_joining: dateOfJoining || null,
              employment_type: employmentType,
              is_currently_employed: true,
            })} loading={addMutation.isPending}>Save</Button>
          </View>
        </Modal>
      </Portal>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F7FA' },
  sectionTitle: { fontSize: 18, marginHorizontal: 16, marginBottom: 4, color: '#1F4E79' },
  helpText: { fontSize: 12, color: '#6C757D', marginHorizontal: 16, marginBottom: 12 },
  card: { marginHorizontal: 16, marginBottom: 8 },
  employer: { fontSize: 16, fontWeight: '600', color: '#1F4E79' },
  designation: { fontSize: 13, marginTop: 2 },
  dates: { fontSize: 11, color: '#6C757D', marginTop: 4 },
  salary: { fontSize: 12, marginTop: 4 },
  type: { fontSize: 11, color: '#6C757D', marginTop: 2, textTransform: 'capitalize' },
  benefit: { fontSize: 11, color: '#198754', marginTop: 4 },
  empty: { margin: 16 },
  addBtn: { marginHorizontal: 16, marginBottom: 24, paddingVertical: 4 },
  modal: { backgroundColor: 'white', padding: 20, margin: 20, borderRadius: 8 },
  input: { marginBottom: 8 },
  label: { fontSize: 12, color: '#6C757D', marginTop: 8, marginBottom: 4 },
  radioRow: { flexDirection: 'row' },
});
