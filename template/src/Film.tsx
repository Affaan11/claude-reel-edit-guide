// Layers, back to front: the recording, pop-up labels, captions. Add your own graphics between them.
import React from 'react';
import {AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame} from 'remotion';
import {H, W, originAt, punchAt} from './lib';
import {Callouts} from './Callouts';
import {Captions} from './Captions';

export const Film: React.FC = () => {
  const fr = useCurrentFrame();
  const o = originAt(fr);
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      <AbsoluteFill style={{transform: `scale(${punchAt(fr)})`, transformOrigin: `${o.x}px ${o.y}px`}}>
        <OffthreadVideo src={staticFile('presenter.mp4')} muted style={{width: W, height: H}} />
      </AbsoluteFill>
      <Callouts fr={fr} />
      <Captions fr={fr} />
    </AbsoluteFill>
  );
};
