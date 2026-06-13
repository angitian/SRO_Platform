import { render, screen } from "@testing-library/react";
import { Modal } from "@/components/ui/modal";

describe("Modal", () => {
  it("should not render when isOpen is false", () => {
    render(
      <Modal isOpen={false} onClose={() => {}}>
        <Modal.Title>Test Modal</Modal.Title>
        <Modal.Content>Test Content</Modal.Content>
      </Modal>
    );
    
    expect(screen.queryByText("Test Modal")).not.toBeInTheDocument();
  });

  it("should render when isOpen is true", () => {
    render(
      <Modal isOpen={true} onClose={() => {}}>
        <Modal.Title>Test Modal</Modal.Title>
        <Modal.Content>Test Content</Modal.Content>
      </Modal>
    );
    
    expect(screen.getByText("Test Modal")).toBeInTheDocument();
    expect(screen.getByText("Test Content")).toBeInTheDocument();
  });

  it("should call onClose when close button is clicked", () => {
    const handleClose = jest.fn();
    render(
      <Modal isOpen={true} onClose={handleClose}>
        <Modal.Title>Test Modal</Modal.Title>
      </Modal>
    );
    
    const closeButton = screen.getByRole("button", { name: /close/i });
    closeButton.click();
    
    expect(handleClose).toHaveBeenCalledTimes(1);
  });
});
