import { MyComposition } from "./Composition";
import { LongComposition } from "./Long";
import { CoverComposition } from "./Cover";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <MyComposition />
      <LongComposition />
      <CoverComposition />
    </>
  );
};
