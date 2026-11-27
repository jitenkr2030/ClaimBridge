import React from 'react';
import { View, StyleSheet, ScrollView, Alert } from 'react-native';
import { Card, Text, Title, Button, Divider, List } from 'react-native-paper';
import { useAuth } from '../context/AuthContext';
import { useNavigation } from '@react-navigation/native';

export default function ProfileScreen() {
  const { user, logout } = useAuth();
  const navigation = useNavigation<any>();

  const handleLogout = () => {
    Alert.alert(
      'Logout',
      'Are you sure?',
      [
        { text: 'Cancel', style: 'cancel' },
        { text: 'Logout', style: 'destructive', onPress: () => logout() },
      ]
    );
  };

  return (
    <ScrollView style={styles.container}>
      <Card style={styles.profileCard}>
        <Card.Content>
          <Title style={styles.name}>{user?.first_name} {user?.last_name}</Title>
          <Text style={styles.phone}>{user?.phone}</Text>
          <Text style={styles.muted}>Member since: {user?.date_joined ? new Date(user.date_joined).toLocaleDateString('en-IN') : '—'}</Text>
        </Card.Content>
      </Card>

      <Card style={styles.card}>
        <Card.Content>
          <Title style={styles.sectionTitle}>Profile</Title>
          <List.Item title="Phone" description={user?.phone} left={() => <List.Icon icon="phone" />} />
          <List.Item title="Email" description={user?.email || 'Not set'} left={() => <List.Icon icon="email" />} />
          <List.Item title="Language" description={user?.preferred_language?.toUpperCase() || 'EN'} left={() => <List.Icon icon="translate" />} />
        </Card.Content>
      </Card>

      <Card style={styles.card}>
        <Card.Content>
          <Title style={styles.sectionTitle}>Verification</Title>
          <List.Item title="Phone Verified" description={user?.phone_verified ? 'Yes' : 'Pending'} left={() => <List.Icon icon="check-circle" />} />
          <List.Item title="KYC Status" description="Check portal" left={() => <List.Icon icon="shield-account" />} />
        </Card.Content>
      </Card>

      <Card style={styles.card}>
        <Card.Content>
          <Title style={styles.sectionTitle}>Support</Title>
          <List.Item title="Request Callback" left={() => <List.Icon icon="phone-in-talk" />} onPress={() => navigation.navigate('Callback')} />
          <List.Item title="FAQs" left={() => <List.Icon icon="help-circle" />} onPress={() => navigation.navigate('FAQs')} />
        </Card.Content>
      </Card>

      <Card style={styles.card}>
        <Card.Content>
          <Title style={styles.sectionTitle}>Privacy & Legal</Title>
          <List.Item title="Privacy Policy" left={() => <List.Icon icon="shield-lock" />} onPress={() => navigation.navigate('Privacy')} />
          <List.Item title="Terms of Service" left={() => <List.Icon icon="file-document" />} onPress={() => navigation.navigate('Terms')} />
          <List.Item title="DPDP Rights" left={() => <List.Icon icon="account-key" />} onPress={() => navigation.navigate('DPDP')} />
        </Card.Content>
      </Card>

      <Button mode="contained" onPress={handleLogout} style={styles.logoutBtn} buttonColor="#DC3545">
        Logout
      </Button>
      <Text style={styles.version}>ClaimBridge v1.0.0</Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F4F7FA' },
  profileCard: { margin: 16, backgroundColor: '#1F4E79' },
  name: { color: '#FFFFFF', fontSize: 20 },
  phone: { color: '#FFFFFF', opacity: 0.9, fontSize: 14 },
  muted: { color: '#FFFFFF', opacity: 0.7, fontSize: 12, marginTop: 4 },
  card: { marginHorizontal: 16, marginBottom: 12 },
  sectionTitle: { fontSize: 16, color: '#1F4E79' },
  logoutBtn: { marginHorizontal: 16, marginBottom: 16, paddingVertical: 4 },
  version: { textAlign: 'center', color: '#6C757D', fontSize: 12, marginBottom: 32 },
});
