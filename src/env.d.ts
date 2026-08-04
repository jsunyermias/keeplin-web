// md:ImportMetaEnv
interface ImportMetaEnv {
  readonly VITE_KEEPLIN_DAEMON_URL?: string;
  readonly VITE_KEEPLIN_DAEMON_USERNAME?: string;
  readonly VITE_KEEPLIN_DAEMON_PASSWORD?: string;
}

// md:ImportMeta
interface ImportMeta {
  readonly env: ImportMetaEnv;
}

// md:NodeProcess
declare const process: {
  readonly env: Record<string, string | undefined>;
};

// md:module module.css
declare module "*.module.css" {
  const classes: Record<string, string>;
  export default classes;
}

// md:module css
declare module "*.css";
