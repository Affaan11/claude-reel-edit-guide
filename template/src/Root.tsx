import React from 'react';
import {Composition} from 'remotion';
import {FPS, TOTAL} from './lib';
import {Film} from './Film';

export const Root: React.FC = () => (
  <Composition id="Film" component={Film} durationInFrames={TOTAL} fps={FPS} width={1080} height={1920} />
);
