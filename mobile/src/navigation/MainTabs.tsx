/**
 * Main bottom-tab navigation for authenticated customer.
 * Includes new screens: Invoices, Appointments, Chat, Feedback.
 */
import React from 'react';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { MaterialCommunityIcons } from '@expo/vector-icons';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import HomeScreen from '../screens/HomeScreen';
import CasesScreen from '../screens/CasesScreen';
import CaseDetailScreen from '../screens/CaseDetailScreen';
import DocumentsScreen from '../screens/DocumentsScreen';
import PaymentsScreen from '../screens/PaymentsScreen';
import InvoicesScreen from '../screens/InvoicesScreen';
import RecoveryScreen from '../screens/RecoveryScreen';
import AppointmentsScreen from '../screens/AppointmentsScreen';
import ChatScreen from '../screens/ChatScreen';
import FeedbackScreen from '../screens/FeedbackScreen';
import BankInfoScreen from '../screens/BankInfoScreen';
import EmploymentInfoScreen from '../screens/EmploymentInfoScreen';
import ProfileScreen from '../screens/ProfileScreen';
import CallbackScreen from '../screens/CallbackScreen';

const Tab = createBottomTabNavigator();
const Stack = createNativeStackNavigator();

function CasesStack() {
  return (
    <Stack.Navigator>
      <Stack.Screen name="CasesList" component={CasesScreen} options={{ title: 'My Cases' }} />
      <Stack.Screen name="CaseDetail" component={CaseDetailScreen} options={({ route }: any) => ({ title: `Case #${route.params?.id}` })} />
      <Stack.Screen name="CaseChat" component={ChatScreen} options={{ title: 'Chat' }} />
      <Stack.Screen name="CaseAppointments" component={AppointmentsScreen} options={{ title: 'Appointments' }} />
      <Stack.Screen name="CaseFeedback" component={FeedbackScreen} options={{ title: 'Feedback' }} />
    </Stack.Navigator>
  );
}

function ProfileStack() {
  return (
    <Stack.Navigator>
      <Stack.Screen name="ProfileMain" component={ProfileScreen} options={{ title: 'Profile' }} />
      <Stack.Screen name="BankInfo" component={BankInfoScreen} options={{ title: 'Bank Accounts' }} />
      <Stack.Screen name="EmploymentInfo" component={EmploymentInfoScreen} options={{ title: 'Employment' }} />
      <Stack.Screen name="Callback" component={CallbackScreen} options={{ title: 'Request Callback' }} />
    </Stack.Navigator>
  );
}

export default function MainTabs() {
  return (
    <Tab.Navigator
      screenOptions={{
        tabBarActiveTintColor: '#1F4E79',
        tabBarInactiveTintColor: '#6C757D',
        headerShown: false,
      }}
    >
      <Tab.Screen
        name="HomeTab"
        component={HomeScreen}
        options={{
          tabBarLabel: 'Home',
          tabBarIcon: ({ color, size }) => (
            <MaterialCommunityIcons name="home" color={color} size={size} />
          ),
        }}
      />
      <Tab.Screen
        name="CasesTab"
        component={CasesStack}
        options={{
          tabBarLabel: 'Cases',
          tabBarIcon: ({ color, size }) => (
            <MaterialCommunityIcons name="file-document" color={color} size={size} />
          ),
        }}
      />
      <Tab.Screen
        name="Documents"
        component={DocumentsScreen}
        options={{
          tabBarIcon: ({ color, size }) => (
            <MaterialCommunityIcons name="folder" color={color} size={size} />
          ),
        }}
      />
      <Tab.Screen
        name="PaymentsTab"
        component={PaymentsScreen}
        options={{
          tabBarLabel: 'Payments',
          tabBarIcon: ({ color, size }) => (
            <MaterialCommunityIcons name="currency-inr" color={color} size={size} />
          ),
        }}
      />
      <Tab.Screen
        name="ProfileTab"
        component={ProfileStack}
        options={{
          tabBarLabel: 'Profile',
          tabBarIcon: ({ color, size }) => (
            <MaterialCommunityIcons name="account" color={color} size={size} />
          ),
        }}
      />
    </Tab.Navigator>
  );
}
