import React from "react";
import { Composition, registerRoot } from "remotion";
import { Main, Props } from "./Main";

const defaults: Props = { durationSec: 5, brand: "@brand", voice: "", sfx: "", scenes: [], chunks: [] };

const Root: React.FC = () => (
  <Composition
    id="Main"
    component={Main as React.FC<any>}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={150}
    defaultProps={defaults}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.ceil((props as Props).durationSec * 30) })}
  />
);

registerRoot(Root);
