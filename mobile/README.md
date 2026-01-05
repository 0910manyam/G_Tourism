# Globetrotter Mobile App

This is the mobile application for the Globetrotter platform, built with React Native and Expo.

## Prerequisites

- Node.js (v16 or later)
- npm or yarn
- Expo CLI (`npm install -g expo-cli`)
- Expo Go app on your mobile device (for testing)

## Setup

1. Install dependencies:
   ```bash
   npm install
   # or
   yarn install
   ```

2. Configure environment variables:
   Create a `.env` file in the mobile directory with the following content:
   ```
   API_BASE_URL=http://your-backend-url.com
   ```

3. Start the development server:
   ```bash
   npm start
   # or
   yarn start
   ```

4. Use the Expo Go app to scan the QR code and run the app on your device.

## Project Structure

- `/src` - Source code
  - `/components` - Reusable UI components
  - `/screens` - App screens
  - `/services` - API and other services
  - `/utils` - Utility functions
  - `/navigation` - Navigation configuration
  - `/assets` - Images, fonts, and other static files

## Available Scripts

- `npm start` - Start the development server
- `npm run android` - Run on Android
- `npm run ios` - Run on iOS
- `npm run web` - Run on web

## Contributing

1. Create a new branch for your feature
2. Commit your changes
3. Push to the branch
4. Create a pull request
