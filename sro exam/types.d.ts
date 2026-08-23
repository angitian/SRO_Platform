declare module 'mammoth' {
  export function convertToHtml(
    input: { path?: string; buffer?: Buffer },
    options?: any
  ): Promise<{ value: string; messages: any[] }>;

  export function extractRawText(
    input: { path?: string; buffer?: Buffer }
  ): Promise<{ value: string; messages: any[] }>;

  export namespace images {
    export function imgElement(
      element: (image: any) => Promise<{ src: string }> | { src: string }
    ): any;
  }
}
