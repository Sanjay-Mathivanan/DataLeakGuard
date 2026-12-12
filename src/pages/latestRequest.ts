export class LatestRequestGeneration {
  private generation = 0;

  begin(): number {
    this.generation += 1;
    return this.generation;
  }

  invalidate(): void {
    this.generation += 1;
  }

  isCurrent(generation: number): boolean {
    return this.generation === generation;
  }
}

export async function settleLatestRequest<T>(
  guard: LatestRequestGeneration,
  generation: number,
  request: () => Promise<T>,
  handlers: {
    onSuccess: (result: T) => void;
    onError: (error: unknown) => void;
    onSettled: () => void;
  }
): Promise<void> {
  try {
    const result = await request();
    if (guard.isCurrent(generation)) handlers.onSuccess(result);
  } catch (error) {
    if (guard.isCurrent(generation)) handlers.onError(error);
  } finally {
    if (guard.isCurrent(generation)) handlers.onSettled();
  }
}
