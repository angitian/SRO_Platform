export function Footer() {
  return (
    <footer className="shrink-0 border-t bg-background py-4 px-6">
      <div className="flex items-center justify-between text-sm text-muted-foreground">
        <p>&copy; {new Date().getFullYear()} SRO Platform V2</p>
        <p>Intelligent Multi-Agent System</p>
      </div>
    </footer>
  );
}
