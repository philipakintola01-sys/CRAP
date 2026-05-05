import { exec } from "child_process";

export function good(x: number) {
  return x + 1;
}

const bad = (input: string) => {
  eval(input);
  exec(input);
};
