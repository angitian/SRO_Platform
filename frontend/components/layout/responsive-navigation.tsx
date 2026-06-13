"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Menu, X, ChevronDown } from "lucide-react";
import { useUIStore } from "@/lib/store/ui-store";

export interface NavItem {
  label: string;
  href: string;
  icon?: React.ReactNode;
  children?: NavItem[];
}

export interface ResponsiveNavigationProps {
  items: NavItem[];
  logo?: React.ReactNode;
  userMenu?: React.ReactNode;
}

export function ResponsiveNavigation({ items, logo, userMenu }: ResponsiveNavigationProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [activeDropdown, setActiveDropdown] = useState<string | null>(null);
  const { sidebarOpen, toggleSidebar } = useUIStore();

  const toggleMobileMenu = () => {
    setMobileMenuOpen(!mobileMenuOpen);
  };

  const toggleDropdown = (label: string) => {
    setActiveDropdown(activeDropdown === label ? null : label);
  };

  return (
    <nav className="sticky top-0 z-50 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      {/* Desktop Header */}
      <div className="container mx-auto px-4">
        <div className="flex h-16 items-center justify-between">
          {/* Logo and Sidebar Toggle */}
          <div className="flex items-center gap-4">
            <Button
              variant="ghost"
              size="icon"
              className="lg:hidden"
              onClick={toggleSidebar}
              aria-label="Toggle sidebar"
            >
              <Menu className="h-5 w-5" />
            </Button>
            {logo}
          </div>

          {/* Desktop Navigation */}
          <div className="hidden lg:flex items-center gap-6">
            {items.map((item) => (
              <NavItemComponent
                key={item.label}
                item={item}
                activeDropdown={activeDropdown}
                onDropdownToggle={toggleDropdown}
              />
            ))}
          </div>

          {/* User Menu */}
          <div className="flex items-center gap-2">
            {userMenu}
            <Button
              variant="ghost"
              size="icon"
              className="lg:hidden"
              onClick={toggleMobileMenu}
              aria-label="Toggle mobile menu"
            >
              {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </Button>
          </div>
        </div>
      </div>

      {/* Mobile Menu */}
      {mobileMenuOpen && (
        <div className="lg:hidden border-t bg-background">
          <div className="container mx-auto px-4 py-4 space-y-2">
            {items.map((item) => (
              <MobileNavItemComponent
                key={item.label}
                item={item}
                activeDropdown={activeDropdown}
                onDropdownToggle={toggleDropdown}
              />
            ))}
          </div>
        </div>
      )}
    </nav>
  );
}

function NavItemComponent({
  item,
  activeDropdown,
  onDropdownToggle,
}: {
  item: NavItem;
  activeDropdown: string | null;
  onDropdownToggle: (label: string) => void;
}) {
  if (item.children) {
    return (
      <div className="relative group">
        <button
          className="flex items-center gap-1 text-sm font-medium hover:text-primary transition-colors"
          onClick={() => onDropdownToggle(item.label)}
          aria-expanded={activeDropdown === item.label}
        >
          {item.label}
          <ChevronDown className="h-4 w-4" />
        </button>
        {activeDropdown === item.label && (
          <div className="absolute left-0 top-full mt-2 w-48 rounded-md border bg-background shadow-lg">
            <div className="p-2 space-y-1">
              {item.children.map((child) => (
                <a
                  key={child.label}
                  href={child.href}
                  className="block px-3 py-2 text-sm hover:bg-muted rounded-md"
                >
                  {child.label}
                </a>
              ))}
            </div>
          </div>
        )}
      </div>
    );
  }

  return (
    <a
      href={item.href}
      className="flex items-center gap-2 text-sm font-medium hover:text-primary transition-colors"
    >
      {item.icon}
      {item.label}
    </a>
  );
}

function MobileNavItemComponent({
  item,
  activeDropdown,
  onDropdownToggle,
}: {
  item: NavItem;
  activeDropdown: string | null;
  onDropdownToggle: (label: string) => void;
}) {
  if (item.children) {
    return (
      <div>
        <button
          className="flex items-center justify-between w-full px-3 py-2 text-sm font-medium hover:bg-muted rounded-md"
          onClick={() => onDropdownToggle(item.label)}
          aria-expanded={activeDropdown === item.label}
        >
          <div className="flex items-center gap-2">
            {item.icon}
            {item.label}
          </div>
          <ChevronDown
            className={`h-4 w-4 transition-transform ${
              activeDropdown === item.label ? "rotate-180" : ""
            }`}
          />
        </button>
        {activeDropdown === item.label && (
          <div className="ml-4 mt-1 space-y-1">
            {item.children.map((child) => (
              <a
                key={child.label}
                href={child.href}
                className="block px-3 py-2 text-sm hover:bg-muted rounded-md"
              >
                {child.label}
              </a>
            ))}
          </div>
        )}
      </div>
    );
  }

  return (
    <a
      href={item.href}
      className="flex items-center gap-2 px-3 py-2 text-sm font-medium hover:bg-muted rounded-md"
    >
      {item.icon}
      {item.label}
    </a>
  );
}
