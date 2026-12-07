export interface FreeSampleItem {
  id: string;
  title: string;
  fileName: string;
  url: string;
  gender: 'male' | 'female';
  style: string;
  durationLabel: string;
  channels: 'Mono' | 'Stereo';
  transcript: string;
}

export const FREE_SAMPLES: FreeSampleItem[] = [
  {
    id: 'male-speaking-1',
    title: 'Male Speaking 1',
    fileName: 'MaleSpeakingTest-1.wav',
    url: '/assets/samples/MaleSpeakingTest-1_931b5ffd.wav',
    gender: 'male',
    style: 'Expressive Narration',
    durationLabel: '~9.5s',
    channels: 'Mono',
    transcript:
      'If you need an expressive voice for comedic gaming, animation, weird science explainers, or just any other casual narration, this is the right voice.',
  },
  {
    id: 'male-speaking-2',
    title: 'Male Speaking 2',
    fileName: 'MaleSpeakingTest-2.wav',
    url: '/assets/samples/MaleSpeakingTest-2_c2e6e7fe.wav',
    gender: 'male',
    style: 'Conversational Voiceover',
    durationLabel: '~6.5s',
    channels: 'Mono',
    transcript:
      'Need a great AI voice? Look no further than this conversational clone trained by a professional voice actor.',
  },
  {
    id: 'male-speaking-3',
    title: 'Male Speaking 3',
    fileName: 'MaleSpeakingTest-3.wav',
    url: '/assets/samples/MaleSpeakingTest-3_d78e8233.wav',
    gender: 'male',
    style: 'Casual Dialogue',
    durationLabel: '~6.6s',
    channels: 'Mono',
    transcript:
      "Sure, I can get you in this week. I've got Thursday at 10 or Friday at 2:30. Which one works better for you?",
  },
  {
    id: 'british-male-speaking-1',
    title: 'British Male Speaking 1',
    fileName: 'BritishMaleSpeakingTest-1.wav',
    url: '/assets/samples/BritishMaleSpeakingTest-1_2999a353.wav',
    gender: 'male',
    style: 'British Narration',
    durationLabel: '~9.2s',
    channels: 'Mono',
    transcript:
      'Natural British male speaking reference clip 1 - clear UK articulation across sustained phrasing.',
  },
  {
    id: 'british-male-speaking-2',
    title: 'British Male Speaking 2',
    fileName: 'BritishMaleSpeakingTest-2.wav',
    url: '/assets/samples/BritishMaleSpeakingTest-2_1fb17a4d.wav',
    gender: 'male',
    style: 'British Conversational',
    durationLabel: '~3.9s',
    channels: 'Mono',
    transcript:
      'Natural British male speaking reference clip 2 - brisk conversational cadence.',
  },
  {
    id: 'british-male-speaking-3',
    title: 'British Male Speaking 3',
    fileName: 'BritishMaleSpeakingTest-3.wav',
    url: '/assets/samples/BritishMaleSpeakingTest-3_2789303a.wav',
    gender: 'male',
    style: 'British Crisp Dialogue',
    durationLabel: '~7.5s',
    channels: 'Mono',
    transcript:
      'Natural British male speaking reference clip 3 - balanced midrange dialogue delivery.',
  },
  {
    id: 'female-speaking-1',
    title: 'Female Speaking 1',
    fileName: 'FemaleSpeakingTest-1.wav',
    url: '/assets/samples/FemaleSpeakingTest-1_bb3d674f.wav',
    gender: 'female',
    style: 'Calm Professional',
    durationLabel: '~7.1s',
    channels: 'Mono',
    transcript:
      "Hi there, I'm here to help with questions, support requests, and quick answers. All delivered with a calm, friendly, professional touch.",
  },
  {
    id: 'female-speaking-2',
    title: 'Female Speaking 2',
    fileName: 'FemaleSpeakingTest-2.wav',
    url: '/assets/samples/FemaleSpeakingTest-2_d1823132.wav',
    gender: 'female',
    style: 'Clear Narration',
    durationLabel: '~7.1s',
    channels: 'Mono',
    transcript:
      'By repeating what students say, teachers can demonstrate that they are listening. By extending what students say...',
  },
  {
    id: 'female-speaking-3',
    title: 'Female Speaking 3',
    fileName: 'FemaleSpeakingTest-3.wav',
    url: '/assets/samples/FemaleSpeakingTest-3_458bd4fc.wav',
    gender: 'female',
    style: 'Friendly Assistant',
    durationLabel: '~7.1s',
    channels: 'Mono',
    transcript:
      "I can help with appointments, reminders, and general questions. If you need a person, I'll make sure you reach the right team.",
  },
  {
    id: 'british-female-speaking-1',
    title: 'British Female Speaking 1',
    fileName: 'BritishFemaleSpeakingTest-1.wav',
    url: '/assets/samples/BritishFemaleSpeakingTest-1_7daa9878.wav',
    gender: 'female',
    style: 'British Clear Neutral',
    durationLabel: '~3.8s',
    channels: 'Mono',
    transcript:
      'Natural British female speaking reference clip 1 - crisp UK consonant clarity.',
  },
  {
    id: 'british-female-speaking-2',
    title: 'British Female Speaking 2',
    fileName: 'BritishFemaleSpeakingTest-2.wav',
    url: '/assets/samples/BritishFemaleSpeakingTest-2_68728009.wav',
    gender: 'female',
    style: 'British Studio Stereo',
    durationLabel: '~4.9s',
    channels: 'Stereo',
    transcript:
      'Natural British female speaking reference clip 2 - stereo UK voiceover reference.',
  },
  {
    id: 'british-female-speaking-3',
    title: 'British Female Speaking 3',
    fileName: 'BritishFemaleSpeakingTest-3.wav',
    url: '/assets/samples/BritishFemaleSpeakingTest-3_b45b8188.wav',
    gender: 'female',
    style: 'British Storytelling',
    durationLabel: '~6.5s',
    channels: 'Mono',
    transcript:
      'Natural British female speaking reference clip 3 - warm narrative tone.',
  },
];
