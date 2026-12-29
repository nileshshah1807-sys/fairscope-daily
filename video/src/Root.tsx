import { MyComposition } from "./Composition";
import { LongComposition } from "./Long";
import { CoverComposition } from "./Cover";
import { ShortCoverComposition } from "./ShortCover";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <MyComposition />
      <LongComposition />
      <CoverComposition />
      <ShortCoverComposition />
    </>
  );
};
