import { Credentials } from '../types/protocol';
export interface SocketPort {
  send(value: unknown): void;
  close(): void;
}
export type OpenSocket = (
  baseUrl: string,
  credentials: Credentials,
  onMessage: (message: unknown) => void,
  onDisconnect: () => void,
  signal: AbortSignal,
) => Promise<SocketPort>;
export const openSocket: OpenSocket = (
  baseUrl,
  credentials,
  onMessage,
  onDisconnect,
  signal,
) =>
  new Promise((resolve, reject) => {
    const ws = new WebSocket(
      baseUrl.replace(/^http/, 'ws') + credentials.websocket_path,
    );
    let ready = false;
    let closed = false;
    const cancel = () => {
      closed = true;
      clearTimeout(timeout);
      signal.removeEventListener('abort', cancel);
      ws.close();
      reject(new Error('Connection cancelled.'));
    };
    const timeout = setTimeout(() => {
      cancel();
    }, 8000);
    signal.addEventListener('abort', cancel, { once: true });
    if (signal.aborted) {
      cancel();
      return;
    }
    ws.onopen = () => {
      if (!closed)
        ws.send(
          JSON.stringify({
            type: 'session.start',
            session_id: credentials.session_id,
            token: credentials.token,
          }),
        );
    };
    ws.onmessage = (event) => {
      if (closed) return;
      try {
        const message = JSON.parse(String(event.data));
        if (!ready) {
          if (
            message.type !== 'session.ready' ||
            message.session_id !== credentials.session_id
          )
            throw new Error();
          ready = true;
          clearTimeout(timeout);
          resolve({
            send(value) {
              if (ws.readyState !== WebSocket.OPEN)
                throw new Error('Disconnected');
              ws.send(JSON.stringify(value));
            },
            close() {
              closed = true;
              signal.removeEventListener('abort', cancel);
              ws.close();
            },
          });
        } else onMessage(message);
      } catch {
        closed = true;
        clearTimeout(timeout);
        ws.close();
        reject(new Error('Invalid backend response.'));
        if (ready) onDisconnect();
      }
    };
    ws.onerror = () => {
      ws.close();
    };
    ws.onclose = () => {
      clearTimeout(timeout);
      signal.removeEventListener('abort', cancel);
      if (!closed) {
        if (ready) onDisconnect();
        else
          reject(
            new Error('Unable to connect. Check backend address and network.'),
          );
      }
    };
  });
