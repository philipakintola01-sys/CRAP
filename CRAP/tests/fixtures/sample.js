const child_process = require("child_process");

function ok(a) {
  return a;
}

const bad = (x) => {
  new Function(x);
  child_process.exec(x);
};
